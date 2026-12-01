-- Cuentas de equipo: el titular de un plan con varios usuarios (Equipo, 5)
-- invita por correo a otras personas, que usan el radar con su plan. Cada
-- miembro conserva su propia cartera, búsquedas y avisos.
--
-- La invitación es una fila con el correo; cuando esa persona entra (Supabase
-- Auth ya ha verificado su correo) homes.radar_cuenta la enlaza. Una persona
-- solo puede estar en un equipo. El servidor decide el plan efectivo
-- (web/lib/radar-server/account.ts) con los datos del titular que devuelve
-- radar_cuenta_json.

CREATE TABLE IF NOT EXISTS homes.radar_equipo_miembro (
  titular_id uuid NOT NULL REFERENCES homes.radar_cuenta(user_id) ON DELETE CASCADE,
  email text NOT NULL CHECK (email = lower(email) AND length(email) BETWEEN 3 AND 254),
  user_id uuid REFERENCES homes.radar_cuenta(user_id) ON DELETE SET NULL,
  invitado_at timestamptz NOT NULL DEFAULT now(),
  unido_at timestamptz,
  PRIMARY KEY (titular_id, email)
);
CREATE UNIQUE INDEX IF NOT EXISTS radar_equipo_miembro_email ON homes.radar_equipo_miembro (email);
CREATE INDEX IF NOT EXISTS radar_equipo_miembro_user ON homes.radar_equipo_miembro (user_id) WHERE user_id IS NOT NULL;
REVOKE ALL ON homes.radar_equipo_miembro FROM PUBLIC, anon, authenticated;
GRANT SELECT ON homes.radar_equipo_miembro TO service_role;

-- Equipo al que pertenece una cuenta (plan del titular), o null.
CREATE OR REPLACE FUNCTION homes.radar_equipo_de(p_user uuid)
RETURNS jsonb
LANGUAGE sql
STABLE
SET search_path = homes, pg_catalog
AS $$
  SELECT jsonb_build_object('titularEmail', t.email, 'plan', t.plan, 'estado', t.estado, 'periodoFin', t.periodo_fin)
  FROM homes.radar_equipo_miembro m JOIN homes.radar_cuenta t ON t.user_id = m.titular_id
  WHERE m.user_id = p_user
  LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION homes.radar_cuenta_json(c homes.radar_cuenta)
RETURNS jsonb
LANGUAGE sql
STABLE
SET search_path = homes, pg_catalog
AS $$
  SELECT jsonb_build_object(
    'userId', c.user_id, 'email', c.email, 'plan', c.plan, 'estado', c.estado, 'periodoFin', c.periodo_fin,
    'stripeCustomerId', c.stripe_customer_id, 'stripeSubscriptionId', c.stripe_subscription_id,
    'zonas', c.zonas, 'avisoFrecuencia', c.aviso_frecuencia, 'ultimoEnvioAt', c.ultimo_envio_at,
    'bajaToken', c.baja_token,
    'avisosSinLeer', (SELECT count(*) FROM homes.radar_aviso a WHERE a.user_id = c.user_id AND a.leido_at IS NULL),
    'equipo', homes.radar_equipo_de(c.user_id)
  );
$$;

-- Devuelve la cuenta (creándola la primera vez) y acepta una invitación pendiente a su correo.
CREATE OR REPLACE FUNCTION public.radar_cuenta(p_user uuid, p_email text)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE c homes.radar_cuenta;
BEGIN
  INSERT INTO homes.radar_cuenta (user_id, email) VALUES (p_user, lower(p_email))
  ON CONFLICT (user_id) DO UPDATE SET email = EXCLUDED.email
    WHERE homes.radar_cuenta.email IS DISTINCT FROM EXCLUDED.email
  RETURNING * INTO c;
  IF c.user_id IS NULL THEN SELECT * INTO c FROM homes.radar_cuenta WHERE user_id = p_user; END IF;
  UPDATE homes.radar_equipo_miembro SET user_id = p_user, unido_at = now()
  WHERE email = lower(p_email) AND user_id IS NULL AND titular_id <> p_user;
  RETURN homes.radar_cuenta_json(c);
END;
$$;

-- Miembros del equipo de un titular.
CREATE OR REPLACE FUNCTION public.radar_equipo(p_user uuid)
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
  SELECT COALESCE(jsonb_agg(jsonb_build_object('email', m.email, 'joined', m.user_id IS NOT NULL,
    'invitedAt', m.invitado_at, 'joinedAt', m.unido_at) ORDER BY m.invitado_at), '[]'::jsonb)
  FROM homes.radar_equipo_miembro m WHERE m.titular_id = p_user;
$$;

-- Invita un correo. p_max: plazas para invitados (usuarios del plan menos el titular).
-- Devuelve ok | repetido | lleno | eres_tu | otro_equipo | eres_miembro.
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
  IF EXISTS (SELECT 1 FROM homes.radar_equipo_miembro WHERE user_id = p_user) THEN RETURN 'eres_miembro'; END IF;
  IF v_email = (SELECT email FROM homes.radar_cuenta WHERE user_id = p_user) THEN RETURN 'eres_tu'; END IF;
  IF EXISTS (SELECT 1 FROM homes.radar_equipo_miembro WHERE titular_id = p_user AND email = v_email) THEN RETURN 'repetido'; END IF;
  IF EXISTS (SELECT 1 FROM homes.radar_equipo_miembro WHERE email = v_email) THEN RETURN 'otro_equipo'; END IF;
  -- Quien ya es titular de un equipo con miembros no puede entrar en otro.
  IF EXISTS (SELECT 1 FROM homes.radar_equipo_miembro m JOIN homes.radar_cuenta c ON c.user_id = m.titular_id WHERE c.email = v_email) THEN
    RETURN 'otro_equipo';
  END IF;
  IF (SELECT count(*) FROM homes.radar_equipo_miembro WHERE titular_id = p_user) >= p_max THEN RETURN 'lleno'; END IF;
  SELECT user_id INTO v_destino FROM homes.radar_cuenta WHERE email = v_email;
  INSERT INTO homes.radar_equipo_miembro (titular_id, email, user_id, unido_at)
  VALUES (p_user, v_email, v_destino, CASE WHEN v_destino IS NOT NULL THEN now() END);
  RETURN 'ok';
END;
$$;

-- El titular quita a alguien (o anula una invitación).
CREATE OR REPLACE FUNCTION public.radar_equipo_quitar(p_user uuid, p_email text)
RETURNS boolean
LANGUAGE sql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
  WITH d AS (DELETE FROM homes.radar_equipo_miembro WHERE titular_id = p_user AND email = lower(btrim(p_email)) RETURNING 1)
  SELECT EXISTS (SELECT 1 FROM d);
$$;

-- Un miembro sale del equipo.
CREATE OR REPLACE FUNCTION public.radar_equipo_salir(p_user uuid)
RETURNS boolean
LANGUAGE sql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
  WITH d AS (DELETE FROM homes.radar_equipo_miembro WHERE user_id = p_user RETURNING 1)
  SELECT EXISTS (SELECT 1 FROM d);
$$;

-- Los avisos usan el plan efectivo: incluyen el equipo de cada cuenta.
CREATE OR REPLACE FUNCTION public.radar_avisos_pendientes()
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
  SELECT jsonb_build_object(
    'desde', COALESCE((SELECT valor FROM homes.radar_cursor WHERE nombre = 'avisos'), 0),
    'eventos', COALESCE((SELECT jsonb_agg(jsonb_build_object('id', e.id, 'proyectoId', e.proyecto_id) ORDER BY e.id)
      FROM homes.radar_evento e
      WHERE e.notificable AND e.id > COALESCE((SELECT valor FROM homes.radar_cursor WHERE nombre = 'avisos'), 0)), '[]'::jsonb),
    'cuentas', COALESCE((SELECT jsonb_agg(jsonb_build_object(
        'userId', c.user_id, 'plan', c.plan, 'estado', c.estado, 'periodoFin', c.periodo_fin, 'zonas', c.zonas,
        'equipo', homes.radar_equipo_de(c.user_id),
        'cartera', (SELECT COALESCE(jsonb_agg(s.proyecto_id), '[]'::jsonb) FROM homes.radar_seguimiento s WHERE s.user_id = c.user_id),
        'busquedas', (SELECT COALESCE(jsonb_agg(jsonb_build_object('id', b.id, 'filters', b.filtros)), '[]'::jsonb)
          FROM homes.radar_busqueda b WHERE b.user_id = c.user_id AND b.avisar)))
      FROM homes.radar_cuenta c WHERE c.aviso_frecuencia <> 'nunca'), '[]'::jsonb)
  );
$$;

REVOKE ALL ON FUNCTION homes.radar_equipo_de(uuid) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.radar_equipo(uuid), public.radar_equipo_invitar(uuid, text, integer),
  public.radar_equipo_quitar(uuid, text), public.radar_equipo_salir(uuid) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.radar_equipo(uuid), public.radar_equipo_invitar(uuid, text, integer),
  public.radar_equipo_quitar(uuid, text), public.radar_equipo_salir(uuid) TO service_role;
