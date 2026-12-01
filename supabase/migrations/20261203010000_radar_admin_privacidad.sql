-- Radar: panel interno de cuentas y protección de datos (descarga y borrado).
--
-- Como el resto de funciones `public.radar_*`, solo las ejecuta el servidor de
-- la web con la clave de servicio. El panel (/admin/radar) va detrás de la
-- sesión de administrador; la descarga y el borrado, detrás de la sesión del
-- propio usuario (web/lib/radar-server/privacy.ts).
--
-- No borra ni reescribe datos existentes: crea dos índices, una tabla de
-- registro de acciones del panel, funciones y una tarea diaria que caduca los
-- accesos de cortesía vencidos.

-- Índices por usuario y por fecha para envíos: el borrado en cascada, la
-- descarga y las métricas de 30 días los leen por índice.
CREATE INDEX IF NOT EXISTS radar_envio_usuario ON homes.radar_envio (user_id, enviado_at DESC);
CREATE INDEX IF NOT EXISTS radar_envio_fecha ON homes.radar_envio (enviado_at);

-- Qué ha hecho cada administrador desde el panel (cambios de plan).
CREATE TABLE IF NOT EXISTS homes.radar_admin_registro (
  id bigserial PRIMARY KEY,
  creado_at timestamptz NOT NULL DEFAULT now(),
  user_id uuid NOT NULL,
  email text NOT NULL,
  accion text NOT NULL,
  detalle jsonb NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX IF NOT EXISTS radar_admin_registro_usuario ON homes.radar_admin_registro (user_id, creado_at DESC);
REVOKE ALL ON homes.radar_admin_registro FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON homes.radar_admin_registro TO service_role;
GRANT USAGE ON SEQUENCE homes.radar_admin_registro_id_seq TO service_role;

-- Cuentas para el panel, las más recientes primero (máx. 1000).
CREATE OR REPLACE FUNCTION public.radar_admin_cuentas()
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
SET statement_timeout = '10s'
AS $$
  SELECT COALESCE(jsonb_agg(x.j ORDER BY x.creado_at DESC), '[]'::jsonb)
  FROM (
    SELECT c.creado_at, jsonb_build_object(
      'userId', c.user_id, 'email', c.email, 'plan', c.plan, 'estado', c.estado, 'periodoFin', c.periodo_fin,
      'stripeCliente', c.stripe_customer_id IS NOT NULL, 'suscripcion', c.stripe_subscription_id IS NOT NULL,
      'creadoAt', c.creado_at, 'ultimoAcceso', u.last_sign_in_at,
      'avisoFrecuencia', c.aviso_frecuencia, 'ultimoEnvioAt', c.ultimo_envio_at,
      'busquedas', (SELECT count(*) FROM homes.radar_busqueda b WHERE b.user_id = c.user_id),
      'cartera', (SELECT count(*) FROM homes.radar_seguimiento s WHERE s.user_id = c.user_id),
      'equipo', homes.radar_equipo_de(c.user_id),
      'miembros', (SELECT COALESCE(jsonb_agg(jsonb_build_object('email', m.email, 'joined', m.user_id IS NOT NULL) ORDER BY m.invitado_at), '[]'::jsonb)
        FROM homes.radar_equipo_miembro m WHERE m.titular_id = c.user_id)
    ) AS j
    FROM homes.radar_cuenta c
    LEFT JOIN auth.users u ON u.id = c.user_id
    ORDER BY c.creado_at DESC
    LIMIT 1000
  ) x;
$$;

-- Métricas básicas. El embudo es del estado actual de cada cuenta (no hay
-- histórico de cambios de plan); los envíos, de los últimos 30 días.
CREATE OR REPLACE FUNCTION public.radar_admin_metricas()
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
SET statement_timeout = '10s'
AS $$
  SELECT jsonb_build_object(
    'cuentas', (SELECT jsonb_build_object(
      'total', count(*),
      'ultimos30', count(*) FILTER (WHERE creado_at >= now() - interval '30 days'),
      'checkout', count(*) FILTER (WHERE stripe_customer_id IS NOT NULL),
      'suscritas', count(*) FILTER (WHERE stripe_subscription_id IS NOT NULL OR estado IN ('prueba', 'impago', 'cancelada')),
      'prueba', count(*) FILTER (WHERE estado = 'prueba'),
      'pago', count(*) FILTER (WHERE estado = 'activa' AND stripe_subscription_id IS NOT NULL),
      'impago', count(*) FILTER (WHERE estado = 'impago'),
      'canceladas', count(*) FILTER (WHERE estado = 'cancelada'),
      'cortesia', count(*) FILTER (WHERE plan <> 'gratis' AND estado = 'activa' AND stripe_subscription_id IS NULL),
      'porPlan', jsonb_build_object(
        'gratis', count(*) FILTER (WHERE plan = 'gratis'),
        'profesional', count(*) FILTER (WHERE plan = 'profesional'),
        'equipo', count(*) FILTER (WHERE plan = 'equipo')),
      'conAvisos', count(*) FILTER (WHERE aviso_frecuencia <> 'nunca' AND (
        EXISTS (SELECT 1 FROM homes.radar_seguimiento s WHERE s.user_id = c.user_id)
        OR EXISTS (SELECT 1 FROM homes.radar_busqueda b WHERE b.user_id = c.user_id AND b.avisar))))
      FROM homes.radar_cuenta c),
    'busquedas', (SELECT jsonb_build_object('total', count(*), 'conAviso', count(*) FILTER (WHERE avisar)) FROM homes.radar_busqueda),
    'cartera', (SELECT count(*) FROM homes.radar_seguimiento),
    'equipos', (SELECT jsonb_build_object(
      'titulares', count(DISTINCT titular_id),
      'unidos', count(*) FILTER (WHERE user_id IS NOT NULL),
      'pendientes', count(*) FILTER (WHERE user_id IS NULL)) FROM homes.radar_equipo_miembro),
    'envios30', (SELECT jsonb_build_object(
      'correos', count(*) FILTER (WHERE ok),
      'fallidos', count(*) FILTER (WHERE NOT ok),
      'avisos', COALESCE(sum(avisos) FILTER (WHERE ok), 0))
      FROM homes.radar_envio WHERE enviado_at >= now() - interval '30 days')
  );
$$;

-- Da un plan (o acceso de cortesía hasta una fecha) a una cuenta sin
-- suscripción de Stripe en curso. p_hasta null = sin fecha de fin.
-- 'gratis' quita el acceso. Las suscripciones se gestionan en Stripe.
CREATE OR REPLACE FUNCTION public.radar_admin_plan(p_user uuid, p_plan text, p_hasta timestamptz, p_nota text)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE c homes.radar_cuenta;
BEGIN
  IF p_plan NOT IN ('gratis', 'profesional', 'equipo') THEN RAISE EXCEPTION 'plan_invalido'; END IF;
  IF p_hasta IS NOT NULL AND p_hasta <= now() THEN RAISE EXCEPTION 'fecha_pasada'; END IF;
  SELECT * INTO c FROM homes.radar_cuenta WHERE user_id = p_user FOR UPDATE;
  IF c.user_id IS NULL THEN RAISE EXCEPTION 'sin_cuenta'; END IF;
  IF c.stripe_subscription_id IS NOT NULL AND c.estado <> 'cancelada' THEN RAISE EXCEPTION 'tiene_suscripcion'; END IF;
  UPDATE homes.radar_cuenta SET
    plan = p_plan,
    estado = 'activa',
    periodo_fin = CASE WHEN p_plan = 'gratis' THEN NULL ELSE p_hasta END,
    stripe_subscription_id = NULL,
    actualizado_at = now()
  WHERE user_id = p_user
  RETURNING * INTO c;
  INSERT INTO homes.radar_admin_registro (user_id, email, accion, detalle)
  VALUES (p_user, c.email, 'plan', jsonb_build_object('plan', p_plan, 'hasta', p_hasta, 'nota', left(COALESCE(p_nota, ''), 300)));
  RETURN homes.radar_cuenta_json(c);
END;
$$;

-- Cortesías vencidas vuelven a gratis: plan de pago, activa, sin suscripción
-- de Stripe y periodo_fin pasado. Las suscripciones de Stripe siempre tienen
-- stripe_subscription_id mientras no están canceladas, así que no se tocan.
CREATE OR REPLACE FUNCTION homes.radar_cortesia_caducar()
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE n integer;
BEGIN
  WITH d AS (
    UPDATE homes.radar_cuenta SET plan = 'gratis', periodo_fin = NULL, actualizado_at = now()
    WHERE plan <> 'gratis' AND estado = 'activa' AND stripe_subscription_id IS NULL AND periodo_fin < now()
    RETURNING user_id, email
  ), r AS (
    INSERT INTO homes.radar_admin_registro (user_id, email, accion, detalle)
    SELECT user_id, email, 'cortesia_caducada', '{}'::jsonb FROM d RETURNING 1
  )
  SELECT count(*) INTO n FROM r;
  RETURN n;
END;
$$;

-- Todos los datos de una cuenta, para descargarlos (art. 15 y 20 RGPD).
-- Recorre las tablas homes.radar_* con columna user_id, así incluye también
-- las que se añadan después; todas se leen por su índice de user_id.
CREATE OR REPLACE FUNCTION public.radar_datos_exportar(p_user uuid)
RETURNS jsonb
LANGUAGE plpgsql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
SET statement_timeout = '15s'
AS $$
DECLARE
  v_out jsonb;
  v_rows jsonb;
  t record;
BEGIN
  SELECT jsonb_build_object(
    'generado', now(),
    'cuenta', to_jsonb(c) - 'baja_token' - 'user_id',
    'acceso', (SELECT jsonb_build_object('email', u.email, 'creado', u.created_at, 'ultimoAcceso', u.last_sign_in_at)
      FROM auth.users u WHERE u.id = c.user_id),
    'equipo', jsonb_build_object(
      'miembroDe', homes.radar_equipo_de(c.user_id),
      'miembros', (SELECT COALESCE(jsonb_agg(jsonb_build_object('email', m.email, 'invitado', m.invitado_at, 'unido', m.unido_at)
        ORDER BY m.invitado_at), '[]'::jsonb) FROM homes.radar_equipo_miembro m WHERE m.titular_id = c.user_id))
  ) INTO v_out
  FROM homes.radar_cuenta c WHERE c.user_id = p_user;
  IF v_out IS NULL THEN RETURN NULL; END IF;

  FOR t IN
    SELECT k.table_name FROM information_schema.columns k
    WHERE k.table_schema = 'homes' AND k.table_name LIKE 'radar\_%' AND k.column_name = 'user_id'
      AND k.table_name NOT IN ('radar_cuenta', 'radar_equipo_miembro', 'radar_admin_registro')
    ORDER BY k.table_name
  LOOP
    EXECUTE format('SELECT COALESCE(jsonb_agg(to_jsonb(x) - ''user_id''), ''[]''::jsonb) FROM homes.%I x WHERE x.user_id = $1', t.table_name)
      INTO v_rows USING p_user;
    v_out := v_out || jsonb_build_object(regexp_replace(t.table_name, '^radar_', ''), v_rows);
  END LOOP;
  RETURN v_out;
END;
$$;

-- Borra los datos del radar de una cuenta. Antes, quita su plaza en un equipo
-- (si no, quedaría como invitación pendiente a su correo). Si es titular, sus
-- miembros se borran en cascada y vuelven a su propio plan. El usuario de
-- Supabase Auth lo borra después el servidor con la API de administración.
CREATE OR REPLACE FUNCTION public.radar_cuenta_borrar(p_user uuid)
RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE v_email text;
BEGIN
  SELECT email INTO v_email FROM homes.radar_cuenta WHERE user_id = p_user FOR UPDATE;
  IF v_email IS NULL THEN RETURN false; END IF;
  DELETE FROM homes.radar_equipo_miembro WHERE user_id = p_user OR email = v_email;
  DELETE FROM homes.radar_cuenta WHERE user_id = p_user;
  RETURN true;
END;
$$;

REVOKE ALL ON FUNCTION public.radar_admin_cuentas(), public.radar_admin_metricas(),
  public.radar_admin_plan(uuid, text, timestamptz, text), homes.radar_cortesia_caducar(),
  public.radar_datos_exportar(uuid), public.radar_cuenta_borrar(uuid) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.radar_admin_cuentas(), public.radar_admin_metricas(),
  public.radar_admin_plan(uuid, text, timestamptz, text),
  public.radar_datos_exportar(uuid), public.radar_cuenta_borrar(uuid) TO service_role;

-- Caducidad de cortesías: una vez al día (la tabla de cuentas es pequeña).
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM cron.job WHERE jobname = 'radar-cortesia-caducar') THEN
    PERFORM cron.unschedule('radar-cortesia-caducar');
  END IF;
  PERFORM cron.schedule('radar-cortesia-caducar', '9 4 * * *', 'SELECT homes.radar_cortesia_caducar()');
END;
$$;
