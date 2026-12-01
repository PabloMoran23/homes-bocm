-- Revisión previa al lanzamiento (PR #1205).

-- 1. Las búsquedas del radar solo las hace el servidor (clave de servicio), que
--    aplica el plan. Con anon/authenticated cualquiera podía saltarse los límites
--    llamando a la API REST de Supabase con la clave pública.
REVOKE EXECUTE ON FUNCTION public.radar_buscar(jsonb), public.radar_detalle(text), public.radar_opciones()
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.radar_buscar(jsonb), public.radar_detalle(text), public.radar_opciones() TO service_role;
REVOKE EXECUTE ON FUNCTION homes.radar_cola_encolar() FROM PUBLIC, anon, authenticated;
