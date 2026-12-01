-- Avisos: pasadas seguidas en las que una tanda no se pudo completar (búsquedas que
-- fallan o falta de tiempo). Tras 3, el cálculo avanza igualmente para no bloquear
-- los avisos de todos por una búsqueda rota.
INSERT INTO homes.radar_cursor (nombre, valor) VALUES ('avisos_reintentos', 0) ON CONFLICT (nombre) DO NOTHING;

CREATE OR REPLACE FUNCTION public.radar_avisos_reintento(p_fallo boolean)
RETURNS bigint
LANGUAGE sql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
  UPDATE homes.radar_cursor SET valor = CASE WHEN p_fallo THEN valor + 1 ELSE 0 END
  WHERE nombre = 'avisos_reintentos'
  RETURNING valor;
$$;
REVOKE ALL ON FUNCTION public.radar_avisos_reintento(boolean) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.radar_avisos_reintento(boolean) TO service_role;
