-- Revisión previa al lanzamiento (PR #1205), segunda parte.

-- 1. Cola del refresco sin clave única: los disparadores ya no esperan al
--    refresco horario (que borra la cola en una transacción larga) ni pierden
--    entradas por bloqueos. Puede haber repetidos; el refresco los agrupa.
ALTER TABLE homes.radar_cola DROP CONSTRAINT IF EXISTS radar_cola_pkey;
ALTER TABLE homes.radar_cola ADD COLUMN IF NOT EXISTS id bigserial;
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = 'homes.radar_cola'::regclass AND contype = 'p') THEN
    ALTER TABLE homes.radar_cola ADD PRIMARY KEY (id);
  END IF;
END $$;

-- 2. Una suscripción que no es la guardada no pisa la cuenta (webhook tardío,
--    enlace de pago antiguo), salvo que sea una nueva en vigor.
CREATE OR REPLACE FUNCTION public.radar_cuenta_suscripcion(p_user uuid, p jsonb)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE c homes.radar_cuenta;
BEGIN
  SELECT * INTO c FROM homes.radar_cuenta WHERE user_id = p_user FOR UPDATE;
  IF c.user_id IS NULL THEN RETURN NULL; END IF;
  IF p ? 'suscripcion' AND c.stripe_subscription_id IS NOT NULL AND c.stripe_subscription_id <> p->>'suscripcion'
     AND COALESCE(p->>'estado', '') NOT IN ('activa', 'prueba') THEN
    RETURN homes.radar_cuenta_json(c);
  END IF;
  UPDATE homes.radar_cuenta SET
    plan = COALESCE(p->>'plan', plan),
    estado = COALESCE(p->>'estado', estado),
    periodo_fin = CASE WHEN p ? 'periodoFin' THEN (p->>'periodoFin')::timestamptz ELSE periodo_fin END,
    stripe_customer_id = COALESCE(p->>'stripeCustomerId', stripe_customer_id),
    stripe_subscription_id = CASE WHEN p ? 'stripeSubscriptionId' THEN p->>'stripeSubscriptionId' ELSE stripe_subscription_id END,
    actualizado_at = now()
  WHERE user_id = p_user
  RETURNING * INTO c;
  RETURN homes.radar_cuenta_json(c);
END;
$$;

-- 3. Cuenta: se lee sin escribir salvo que haga falta (cada búsqueda la pide).
CREATE OR REPLACE FUNCTION public.radar_cuenta(p_user uuid, p_email text)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE c homes.radar_cuenta;
BEGIN
  SELECT * INTO c FROM homes.radar_cuenta WHERE user_id = p_user;
  IF c.user_id IS NULL OR c.email IS DISTINCT FROM lower(p_email) THEN
    INSERT INTO homes.radar_cuenta (user_id, email) VALUES (p_user, lower(p_email))
    ON CONFLICT (user_id) DO UPDATE SET email = EXCLUDED.email
    RETURNING * INTO c;
  END IF;
  IF EXISTS (SELECT 1 FROM homes.radar_equipo_miembro WHERE email = lower(p_email) AND user_id IS NULL AND titular_id <> p_user) THEN
    UPDATE homes.radar_equipo_miembro SET user_id = p_user, unido_at = now()
    WHERE email = lower(p_email) AND user_id IS NULL AND titular_id <> p_user;
  END IF;
  RETURN homes.radar_cuenta_json(c);
END;
$$;

-- 4. Equipos: solo cuentan los de titulares con plan Equipo; las invitaciones
--    caducadas no bloquean a nadie; máximo 20 invitaciones al día por titular.
CREATE TABLE IF NOT EXISTS homes.radar_equipo_envio (
  titular_id uuid NOT NULL REFERENCES homes.radar_cuenta(user_id) ON DELETE CASCADE,
  enviado_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS radar_equipo_envio_titular ON homes.radar_equipo_envio (titular_id, enviado_at DESC);
REVOKE ALL ON homes.radar_equipo_envio FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION homes.radar_equipo_activo(p_titular uuid)
RETURNS boolean LANGUAGE sql STABLE SET search_path = homes, pg_catalog
AS $$ SELECT EXISTS (SELECT 1 FROM homes.radar_cuenta WHERE user_id = p_titular AND plan = 'equipo'); $$;

CREATE OR REPLACE FUNCTION public.radar_equipo_invitar(p_user uuid, p_email text, p_max integer)
RETURNS text
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_email text := lower(btrim(p_email));
  v_destino uuid;
BEGIN
  PERFORM 1 FROM homes.radar_cuenta WHERE user_id = p_user FOR UPDATE;
  IF EXISTS (SELECT 1 FROM homes.radar_equipo_miembro WHERE user_id = p_user AND homes.radar_equipo_activo(titular_id)) THEN RETURN 'eres_miembro'; END IF;
  IF v_email = (SELECT email FROM homes.radar_cuenta WHERE user_id = p_user) THEN RETURN 'eres_tu'; END IF;
  IF EXISTS (SELECT 1 FROM homes.radar_equipo_miembro WHERE titular_id = p_user AND email = v_email) THEN RETURN 'repetido'; END IF;
  IF (SELECT count(*) FROM homes.radar_equipo_envio WHERE titular_id = p_user AND enviado_at > now() - interval '1 day') >= 20 THEN RETURN 'limite'; END IF;
  -- Una invitación de un equipo que ya no existe (titular sin plan Equipo) se libera.
  DELETE FROM homes.radar_equipo_miembro WHERE email = v_email AND NOT homes.radar_equipo_activo(titular_id);
  IF EXISTS (SELECT 1 FROM homes.radar_equipo_miembro WHERE email = v_email) THEN RETURN 'otro_equipo'; END IF;
  IF EXISTS (SELECT 1 FROM homes.radar_equipo_miembro m JOIN homes.radar_cuenta c ON c.user_id = m.titular_id WHERE c.email = v_email) THEN
    RETURN 'otro_equipo';
  END IF;
  IF (SELECT count(*) FROM homes.radar_equipo_miembro WHERE titular_id = p_user) >= p_max THEN RETURN 'lleno'; END IF;
  SELECT user_id INTO v_destino FROM homes.radar_cuenta WHERE email = v_email;
  INSERT INTO homes.radar_equipo_miembro (titular_id, email, user_id, unido_at)
  VALUES (p_user, v_email, v_destino, CASE WHEN v_destino IS NOT NULL THEN now() END);
  INSERT INTO homes.radar_equipo_envio (titular_id) VALUES (p_user);
  RETURN 'ok';
END;
$$;

-- 5. Acceso: cuenta por correo exacto (la API de administración busca por
--    subcadena y pagina) y si tiene contraseña aunque entrara con Google.
CREATE OR REPLACE FUNCTION public.radar_usuario_por_correo(p_email text)
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = auth, pg_catalog
AS $$
  SELECT jsonb_build_object('id', u.id, 'confirmed', u.email_confirmed_at IS NOT NULL,
    'providers', COALESCE(u.raw_app_meta_data->'providers', '[]'::jsonb),
    'password', u.encrypted_password IS NOT NULL AND u.encrypted_password <> '')
  FROM auth.users u WHERE lower(u.email) = lower(btrim(p_email)) AND u.deleted_at IS NULL
  ORDER BY u.created_at LIMIT 1;
$$;
REVOKE ALL ON FUNCTION public.radar_usuario_por_correo(text) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.radar_usuario_por_correo(text) TO service_role;

-- 6. Envío de resúmenes: una sola tanda a la vez (reserva con caducidad), como
--    mucho 40 avisos por cuenta y descarte de los que ya no tienen ficha.
INSERT INTO homes.radar_cursor (nombre, valor) VALUES ('envio_reserva', 0) ON CONFLICT (nombre) DO NOTHING;

CREATE OR REPLACE FUNCTION public.radar_envios_reservar(p_segundos integer)
RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE v_ahora bigint := extract(epoch FROM now())::bigint;
BEGIN
  UPDATE homes.radar_cursor SET valor = v_ahora
  WHERE nombre = 'envio_reserva' AND valor < v_ahora - GREATEST(p_segundos, 60);
  RETURN FOUND;
END;
$$;

CREATE OR REPLACE FUNCTION public.radar_envios_liberar()
RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path = homes, pg_catalog
AS $$ UPDATE homes.radar_cursor SET valor = 0 WHERE nombre = 'envio_reserva'; $$;

CREATE OR REPLACE FUNCTION public.radar_avisos_descartar(p_user uuid, p_avisos bigint[])
RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path = homes, pg_catalog
AS $$ UPDATE homes.radar_aviso SET enviado_at = now() WHERE user_id = p_user AND id = ANY (p_avisos) AND enviado_at IS NULL; $$;

CREATE OR REPLACE FUNCTION public.radar_envios_pendientes(p_forzar boolean DEFAULT false)
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
  SELECT COALESCE(jsonb_agg(jsonb_build_object(
    'cuenta', homes.radar_cuenta_json(c),
    'avisos', (SELECT jsonb_agg(jsonb_build_object(
        'id', a.id, 'motivo', a.motivo,
        'busqueda', (SELECT b.nombre FROM homes.radar_busqueda b WHERE b.user_id = a.user_id AND b.id = a.busqueda_id),
        'evento', jsonb_build_object('tipo', e.tipo, 'detalle', e.detalle, 'hechoFecha', e.hecho_fecha),
        'tarjeta', (SELECT homes.radar_tarjeta(f) FROM homes.radar_ficha f WHERE f.id = a.proyecto_id)
      ) ORDER BY a.creado_at, a.id)
      FROM (SELECT * FROM homes.radar_aviso a0 WHERE a0.user_id = c.user_id AND a0.enviado_at IS NULL ORDER BY a0.creado_at, a0.id LIMIT 40) a
      JOIN homes.radar_evento e ON e.id = a.evento_id)
  )), '[]'::jsonb)
  FROM homes.radar_cuenta c
  WHERE c.user_id IN (SELECT c0.user_id FROM homes.radar_cuenta c0
        WHERE c0.aviso_frecuencia <> 'nunca'
          AND EXISTS (SELECT 1 FROM homes.radar_aviso a WHERE a.user_id = c0.user_id AND a.enviado_at IS NULL)
          AND (p_forzar
            OR c0.aviso_frecuencia = 'inmediata'
            OR (c0.aviso_frecuencia = 'diaria' AND COALESCE(c0.ultimo_envio_at, '-infinity') < now() - interval '20 hours')
            OR (c0.aviso_frecuencia = 'semanal' AND COALESCE(c0.ultimo_envio_at, '-infinity') < now() - interval '6 days 20 hours'))
        ORDER BY c0.ultimo_envio_at NULLS FIRST LIMIT 200);
$$;

REVOKE ALL ON FUNCTION public.radar_envios_reservar(integer), public.radar_envios_liberar(), public.radar_avisos_descartar(uuid, bigint[]),
  homes.radar_equipo_activo(uuid) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.radar_envios_reservar(integer), public.radar_envios_liberar(), public.radar_avisos_descartar(uuid, bigint[]) TO service_role;

-- 7. Búsqueda en modo «solo ids» para los avisos (sin tarjetas ni recuentos).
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

  -- Solo ids (avisos): sin tarjetas, recuentos ni mapa.
  IF COALESCE((p->>'soloIds')::boolean, false) THEN
    EXECUTE format('SELECT COALESCE(jsonb_agg(x.id), ''[]''::jsonb) FROM (SELECT i.id FROM homes.radar_indice i WHERE %s AND %s LIMIT 5000) x',
      array_to_string(v_w, ' AND '), CASE WHEN v_etapa IS NULL THEN 'true' ELSE format('i.etapa = %L', v_etapa) END) INTO v_out;
    RETURN jsonb_build_object('ids', v_out);
  END IF;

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

-- 8. Índices creados fuera de migraciones (ya existen en producción).
CREATE INDEX IF NOT EXISTS radar_indice_etiquetas ON homes.radar_indice USING gin (etiquetas);
CREATE INDEX IF NOT EXISTS radar_indice_op_distrito ON homes.radar_indice (distrito, hito_fecha DESC NULLS LAST) WHERE operacion AND distrito IS NOT NULL;
CREATE INDEX IF NOT EXISTS radar_indice_fuente ON homes.radar_indice (fuente);
