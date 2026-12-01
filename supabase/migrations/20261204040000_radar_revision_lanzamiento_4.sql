-- Revisión previa al lanzamiento (PR #1205), cuarta parte.

-- 1. Un equipo está activo con la misma regla que la web (subscriptionPlan): plan
--    Equipo y no cancelado ni impagado con el periodo ya vencido.
CREATE OR REPLACE FUNCTION homes.radar_equipo_activo(p_titular uuid)
RETURNS boolean LANGUAGE sql STABLE SET search_path = homes, pg_catalog
AS $$
  SELECT EXISTS (SELECT 1 FROM homes.radar_cuenta
    WHERE user_id = p_titular AND plan = 'equipo'
      AND NOT (estado IN ('cancelada', 'impago') AND COALESCE(periodo_fin < now(), true)));
$$;

-- 2. Búsqueda de cuenta por correo con el índice de auth.users (los correos se guardan en minúsculas).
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
  FROM auth.users u WHERE u.email = lower(btrim(p_email)) AND u.deleted_at IS NULL
  ORDER BY u.created_at LIMIT 1;
$$;
