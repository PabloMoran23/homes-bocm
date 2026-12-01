-- Etiquetas de contenido del radar: qué se hace, tipo de vivienda, promotor y señales.
-- Generado por analisis/etiquetas/generar_migracion.py.
--
-- Las reglas viven en analisis/etiquetas/reglas.py, que clasifica en bloque en
-- local y genera homes.radar_etiquetas_de (misma lógica en SQL) para las fichas
-- nuevas o cambiadas. Así la base solo etiqueta lo que entra por la cola.
--
--   * homes.radar_etiqueta: etiquetas por ficha (planeamiento, licencia, anuncio).
--   * homes.radar_etiquetar(ids): recalcula las de esas fichas (lecturas por índice).
--   * homes.radar_indice.etiquetas + índice GIN; las fichas «hace:no_urbanistico»
--     dejan de contar como operación (actas, empleo, fiestas, decretos ajenos…).
--   * homes.radar_buscar: filtros hace / vivienda / quien / senal y etiquetas en la tarjeta.
--   * homes.radar_cache_opciones(): opciones de filtros, con recuento por etiqueta.

-- Generado por analisis/etiquetas/reglas.py: no editar a mano.
CREATE OR REPLACE FUNCTION homes.radar_norm(p text)
RETURNS text LANGUAGE sql IMMUTABLE PARALLEL SAFE
AS $$ SELECT regexp_replace(translate(lower(COALESCE(p, '')), 'áéíóúàèìòùäëïöüâêîôûñç·', 'aeiouaeiouaeiouaeiounc.'), '\s+', ' ', 'g'); $$;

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
    RETURN ARRAY[CASE trim(homes.radar_norm(split_part(p_titulo, ' · ', 1))) WHEN 'obra nueva' THEN 'hace:obra_nueva' WHEN 'primera ocupacion' THEN 'hace:obra_terminada' WHEN 'local a vivienda' THEN 'hace:cambio_uso' WHEN 'demolicion' THEN 'hace:demolicion' WHEN 'rehabilitacion integral' THEN 'hace:regeneracion' WHEN 'obra mayor residencial' THEN 'hace:obra_en_edificio' ELSE 'hace:obra_en_edificio' END];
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


REVOKE ALL ON FUNCTION homes.radar_etiquetas_de(text, text, text, text[], double precision, boolean, text, text, text, text[]) FROM PUBLIC, anon, authenticated;

CREATE TABLE IF NOT EXISTS homes.radar_etiqueta (
  id text PRIMARY KEY,
  etiquetas text[] NOT NULL DEFAULT '{}',
  actualizado_at timestamptz NOT NULL DEFAULT now()
);
REVOKE ALL ON homes.radar_etiqueta FROM PUBLIC, anon, authenticated;
GRANT SELECT ON homes.radar_etiqueta TO service_role;

ALTER TABLE homes.radar_indice ADD COLUMN IF NOT EXISTS etiquetas text[] NOT NULL DEFAULT '{}';

-- Etiqueta unas fichas leyendo solo sus filas (por clave primaria / índice).
CREATE OR REPLACE FUNCTION homes.radar_etiquetar(p_ids text[])
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_n integer;
BEGIN
  IF COALESCE(cardinality(p_ids), 0) = 0 THEN RETURN 0; END IF;
  WITH calc AS (
    SELECT p.id, homes.radar_etiquetas_de('planeamiento', p.titulo, p.instrumento, p.usos, p.viviendas, p.es_urbanismo,
      i.resumen, d.objeto, d.cifras, d.promotores) AS etiquetas
    FROM homes.radar_ficha_plan p
    LEFT JOIN homes.proyecto_investigacion i ON i.id = p.inv_id
    LEFT JOIN LATERAL (
      SELECT string_agg(x.valor, ' ' ORDER BY x.id) FILTER (WHERE x.bloque = 'programa' OR homes.radar_norm(x.etiqueta) ~ '^(objeto|actividad|contenido)') AS objeto,
             string_agg(x.etiqueta || ' ' || x.valor, ' ' ORDER BY x.id) FILTER (WHERE x.bloque IN ('cifras', 'programa')) AS cifras,
             array_agg(x.valor ORDER BY x.id) FILTER (WHERE x.bloque = 'actores' AND x.clave = 'promotor') AS promotores
      FROM homes.proyecto_dato_extra x
      WHERE x.investigacion_id = p.inv_id AND x.bloque IN ('programa', 'cifras', 'actores') AND x.publicable
    ) d ON true
    WHERE p.id = ANY (p_ids)
    UNION ALL
    SELECT a.id, homes.radar_etiquetas_de('anuncio', a.titulo, a.instrumento, a.usos, a.viviendas, NULL, a.buscar, NULL, NULL, NULL)
    FROM homes.radar_anuncio a WHERE a.id = ANY (p_ids)
    UNION ALL
    SELECT l.id, homes.radar_etiquetas_de('licencia', l.titulo, NULL, l.usos, l.viviendas, NULL, NULL, NULL, NULL, NULL)
    FROM homes.radar_licencia l WHERE l.id = ANY (p_ids)
  ), w AS (
    INSERT INTO homes.radar_etiqueta AS e (id, etiquetas, actualizado_at)
    SELECT id, etiquetas, now() FROM calc
    ON CONFLICT (id) DO UPDATE SET etiquetas = EXCLUDED.etiquetas, actualizado_at = now()
    WHERE e.etiquetas IS DISTINCT FROM EXCLUDED.etiquetas
    RETURNING 1
  )
  SELECT count(*) INTO v_n FROM w;
  -- Los anuncios marcan que se han revisado aunque no cambien sus etiquetas.
  UPDATE homes.radar_etiqueta e SET actualizado_at = now()
  FROM homes.radar_anuncio a WHERE a.id = e.id AND e.id = ANY (p_ids) AND e.actualizado_at < a.generado_at;
  RETURN v_n;
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_etiquetar(text[]) FROM PUBLIC, anon, authenticated;

-- Anuncios nuevos o cambiados desde su última etiqueta (la tabla es pequeña).
CREATE OR REPLACE FUNCTION homes.radar_anuncios_sin_etiquetar()
RETURNS text[]
LANGUAGE sql
STABLE
SET search_path = homes, pg_catalog
AS $$
  SELECT COALESCE(array_agg(a.id), '{}') FROM homes.radar_anuncio a
  LEFT JOIN homes.radar_etiqueta e ON e.id = a.id
  WHERE e.id IS NULL OR e.actualizado_at < a.generado_at;
$$;
REVOKE ALL ON FUNCTION homes.radar_anuncios_sin_etiquetar() FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION homes.radar_cache_opciones()
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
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
      'instrumentos', (SELECT COALESCE(jsonb_agg(v ORDER BY v), '[]'::jsonb) FROM (SELECT DISTINCT instrumento v FROM homes.radar_indice WHERE operacion AND instrumento IS NOT NULL) x)
    ), now()
    FROM homes.radar_indice WHERE operacion
    ON CONFLICT (clave) DO UPDATE SET datos = EXCLUDED.datos, generado_at = EXCLUDED.generado_at;
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_cache_opciones() FROM PUBLIC, anon, authenticated;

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
  SELECT f.id, f.fuente,
    (f.es_urbanismo AND f.clase = 'operacion' AND f.principal AND NOT ('hace:no_urbanistico' = ANY (COALESCE(e.etiquetas, '{}')))) IS TRUE AS operacion,
    f.titulo, f.municipio, f.municipio_slug, f.provincia, f.lat, f.lng, COALESCE(f.ubicacion_exacta, false) AS ubicacion_exacta,
    f.etapa, f.instrumento, COALESCE(f.usos, '{}') AS usos, f.viviendas,
    GREATEST(f.superficie_m2, f.edificabilidad_m2) AS sup_max, COALESCE(f.tiene_promotor, false) AS tiene_promotor,
    f.hito_fecha, COALESCE(f.completitud, 0) AS completitud, left(COALESCE(f.buscar, ''), 600) AS buscar,
    COALESCE(e.etiquetas, '{}') AS etiquetas
  FROM homes.radar_ficha f
  LEFT JOIN homes.radar_etiqueta e ON e.id = f.id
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
    etiquetas = EXCLUDED.etiquetas
    WHERE (i.fuente, i.operacion, i.titulo, i.municipio, i.municipio_slug, i.provincia, i.lat, i.lng, i.ubicacion_exacta, i.etapa, i.instrumento, i.usos, i.viviendas, i.sup_max, i.tiene_promotor, i.hito_fecha, i.completitud, i.buscar, i.etiquetas) IS DISTINCT FROM (EXCLUDED.fuente, EXCLUDED.operacion, EXCLUDED.titulo, EXCLUDED.municipio, EXCLUDED.municipio_slug, EXCLUDED.provincia, EXCLUDED.lat, EXCLUDED.lng, EXCLUDED.ubicacion_exacta, EXCLUDED.etapa, EXCLUDED.instrumento, EXCLUDED.usos, EXCLUDED.viviendas, EXCLUDED.sup_max, EXCLUDED.tiene_promotor, EXCLUDED.hito_fecha, EXCLUDED.completitud, EXCLUDED.buscar, EXCLUDED.etiquetas)
    RETURNING i.id)
  SELECT array_agg(id) INTO v_cambiadas FROM w;

  v_eventos := homes.radar_eventos(v_cambiadas);

  IF v_cambiadas IS NOT NULL OR v_borradas IS NOT NULL OR NOT EXISTS (SELECT 1 FROM homes.radar_cache WHERE clave = 'opciones') THEN
    PERFORM homes.radar_cache_opciones();
  END IF;

  RETURN jsonb_build_object('recalculadas', cardinality(v_ids), 'cambiadas', COALESCE(cardinality(v_cambiadas), 0),
    'borradas', COALESCE(cardinality(v_borradas), 0), 'eventos', v_eventos);
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_indice_sincronizar(text[], text[]) FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION homes.radar_buscar(p jsonb)
RETURNS jsonb
LANGUAGE plpgsql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_alcance text := COALESCE(NULLIF(p->>'alcance', ''), 'novedades');
  v_ids text[] := CASE WHEN jsonb_typeof(p->'ids') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'ids')) END;
  v_zp text[] := CASE WHEN jsonb_typeof(p->'zonaProvincias') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'zonaProvincias')) END;
  v_zm text[] := CASE WHEN jsonb_typeof(p->'zonaMunicipios') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'zonaMunicipios')) END;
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
  IF v_zp IS NOT NULL OR v_zm IS NOT NULL THEN
    v_w := v_w || format('(i.provincia = ANY (%L::text[]) OR i.municipio_slug = ANY (%L::text[]))', COALESCE(v_zp, '{}'), COALESCE(v_zm, '{}'));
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
        i.viviendas, i.sup_max, i.completitud, i.tiene_promotor, i.hito_fecha, i.etiquetas
      FROM homes.radar_indice i
      WHERE %1$s
    ),
    filtrado AS MATERIALIZED (
      SELECT * FROM base i WHERE %2$s
    ),
    pagina AS (
      SELECT i.id, i.etiquetas, row_number() OVER (ORDER BY %3$s) AS ord
      FROM (SELECT * FROM filtrado i ORDER BY %3$s OFFSET %4$s LIMIT %5$s) i
    )
    SELECT jsonb_build_object(
      'total', (SELECT count(*) FROM filtrado),
      'pagina', %6$s,
      'porPagina', %5$s,
      'filas', COALESCE((SELECT jsonb_agg(homes.radar_tarjeta(rf) || jsonb_build_object('etiquetas', to_jsonb(pg.etiquetas)) ORDER BY pg.ord)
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
$$;
REVOKE ALL ON FUNCTION homes.radar_buscar(jsonb) FROM PUBLIC, anon, authenticated;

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
  PERFORM homes.radar_etiquetar(v_ids || homes.radar_anuncios_sin_etiquetar());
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
  PERFORM homes.radar_etiquetar(v_ids || homes.radar_anuncios_sin_etiquetar());
  RETURN homes.radar_indice_sincronizar(v_ids);
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_refrescar_todo() FROM PUBLIC, anon, authenticated;

DO $cron$
BEGIN
  PERFORM cron.alter_job(jobid,
    command := 'SET statement_timeout = ''10min''; SELECT homes.refresh_radar_licencia(); SELECT homes.radar_etiquetar(ARRAY(SELECT l.id FROM homes.radar_licencia l WHERE NOT EXISTS (SELECT 1 FROM homes.radar_etiqueta e WHERE e.id = l.id))); SELECT homes.radar_indice_sincronizar(''{}''::text[], ARRAY[''licencia''])')
  FROM cron.job WHERE jobname = 'refresh-radar-licencia';
EXCEPTION WHEN OTHERS THEN
  RAISE WARNING 'radar cron not updated: %', SQLERRM;
END
$cron$;

-- La carga inicial de etiquetas se hace desde local (analisis/etiquetas/subir.py),
-- que después rellena radar_indice.etiquetas por tandas, crea el índice GIN y
-- recalcula la caché.
