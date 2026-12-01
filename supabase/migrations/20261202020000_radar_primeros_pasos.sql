-- Radar: primeros pasos tras un alta de pago (Profesional o Equipo).
--
-- La web guía a quien acaba de pagar para elegir su provincia (Profesional),
-- crear su primera búsqueda con avisos y activar la frecuencia de avisos, e
-- invitar a su equipo (Equipo). `primeros_pasos_at` marca que ya lo hizo (o lo
-- descartó) para no volver a mostrarlo. CREATE OR REPLACE conserva los permisos
-- (solo service_role).

ALTER TABLE homes.radar_cuenta ADD COLUMN IF NOT EXISTS primeros_pasos_at timestamptz;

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
    'equipo', homes.radar_equipo_de(c.user_id),
    'primerosPasosAt', c.primeros_pasos_at
  );
$$;

CREATE OR REPLACE FUNCTION public.radar_cuenta_preferencias(p_user uuid, p jsonb)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE c homes.radar_cuenta;
BEGIN
  UPDATE homes.radar_cuenta SET
    zonas = COALESCE(p->'zonas', zonas),
    aviso_frecuencia = COALESCE(p->>'avisoFrecuencia', aviso_frecuencia),
    primeros_pasos_at = CASE WHEN (p->>'primerosPasos')::boolean THEN COALESCE(primeros_pasos_at, now()) ELSE primeros_pasos_at END,
    actualizado_at = now()
  WHERE user_id = p_user
  RETURNING * INTO c;
  RETURN homes.radar_cuenta_json(c);
END;
$$;
