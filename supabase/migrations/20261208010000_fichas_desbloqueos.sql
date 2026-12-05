-- Fichas completas por nivel de cuenta.
--
-- 1. Desbloqueos: una cuenta gratuita abre hasta N fichas completas al mes
--    (N lo fija la web, web/lib/ficha-acceso.ts). Una ficha desbloqueada se
--    queda abierta ese mes natural (hora de Madrid); el mes siguiente se
--    vuelve a tener el cupo entero.
-- 2. Analítica: eventos nuevos del embudo ficha → cuenta → pago.
--
-- Solo lo usa el servidor de la web con la clave de servicio, como el resto
-- de funciones `public.radar_*`.

CREATE TABLE IF NOT EXISTS homes.radar_ficha_desbloqueo (
  user_id uuid NOT NULL REFERENCES homes.radar_cuenta(user_id) ON DELETE CASCADE,
  proyecto_id text NOT NULL CHECK (length(proyecto_id) BETWEEN 1 AND 200),
  mes date NOT NULL,
  creado_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, mes, proyecto_id)
);

REVOKE ALL ON homes.radar_ficha_desbloqueo FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, DELETE ON homes.radar_ficha_desbloqueo TO service_role;

CREATE OR REPLACE FUNCTION homes.radar_mes_actual()
RETURNS date
LANGUAGE sql
STABLE
SET search_path = pg_catalog
AS $$ SELECT date_trunc('month', now() AT TIME ZONE 'Europe/Madrid')::date $$;

-- Desbloqueos del mes en curso: {"usados": n, "ids": [...]}.
CREATE OR REPLACE FUNCTION public.radar_ficha_desbloqueos(p_user uuid)
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
  SELECT jsonb_build_object(
    'usados', count(*),
    'ids', coalesce(jsonb_agg(proyecto_id ORDER BY creado_at), '[]'::jsonb)
  )
  FROM homes.radar_ficha_desbloqueo
  WHERE user_id = p_user AND mes = homes.radar_mes_actual();
$$;

-- Desbloquea una ficha si queda cupo. Devuelve {"ok", "ya", "usados"}.
-- Volver a abrir una ficha ya desbloqueada este mes no gasta cupo.
CREATE OR REPLACE FUNCTION public.radar_ficha_desbloquear(p_user uuid, p_proyecto text, p_limite integer)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_mes date := homes.radar_mes_actual();
  v_usados integer;
BEGIN
  IF p_proyecto IS NULL OR length(p_proyecto) NOT BETWEEN 1 AND 200 THEN
    RAISE EXCEPTION 'proyecto no válido';
  END IF;
  -- Un desbloqueo a la vez por cuenta: dos pestañas no pasan del cupo.
  PERFORM pg_advisory_xact_lock(hashtextextended('radar_ficha_desbloqueo:' || p_user::text, 0));
  IF EXISTS (SELECT 1 FROM homes.radar_ficha_desbloqueo WHERE user_id = p_user AND mes = v_mes AND proyecto_id = p_proyecto) THEN
    SELECT count(*) INTO v_usados FROM homes.radar_ficha_desbloqueo WHERE user_id = p_user AND mes = v_mes;
    RETURN jsonb_build_object('ok', true, 'ya', true, 'usados', v_usados);
  END IF;
  SELECT count(*) INTO v_usados FROM homes.radar_ficha_desbloqueo WHERE user_id = p_user AND mes = v_mes;
  IF v_usados >= p_limite THEN
    RETURN jsonb_build_object('ok', false, 'ya', false, 'usados', v_usados);
  END IF;
  INSERT INTO homes.radar_ficha_desbloqueo (user_id, proyecto_id, mes) VALUES (p_user, p_proyecto, v_mes);
  RETURN jsonb_build_object('ok', true, 'ya', false, 'usados', v_usados + 1);
END;
$$;

REVOKE ALL ON FUNCTION public.radar_ficha_desbloqueos(uuid), public.radar_ficha_desbloquear(uuid, text, integer),
  homes.radar_mes_actual() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.radar_ficha_desbloqueos(uuid), public.radar_ficha_desbloquear(uuid, text, integer),
  homes.radar_mes_actual() TO service_role;

-- Analítica: mismos eventos de siempre más los del embudo de pago.
do $$
declare
  constraint_name text;
begin
  for constraint_name in
    select con.conname
    from pg_constraint con
    where con.conrelid = 'public.homes_analytics_events'::regclass
      and con.contype = 'c'
      and pg_get_constraintdef(con.oid) ilike '%event_name%'
  loop
    execute format('alter table public.homes_analytics_events drop constraint %I', constraint_name);
  end loop;
end $$;

alter table public.homes_analytics_events
  add constraint homes_analytics_events_event_name_check
  check (event_name in (
    'page_view',
    'page_engagement',
    'document_click',
    'outbound_click',
    'boletin_buscar',
    'ficha_proyecto_ver',
    'estadisticas_filtro',
    'mapa_buscar',
    'mapa_seleccionar',
    'ficha_pestana',
    'seguir_visto',
    'seguir_clic',
    'seguir_alta',
    'seguir_segmento',
    'ficha_bloqueo_visto',
    'ficha_bloqueo_clic',
    'ficha_desbloqueo',
    'planes_ver',
    'planes_elegir',
    'pago_inicio'
  )) not valid;
