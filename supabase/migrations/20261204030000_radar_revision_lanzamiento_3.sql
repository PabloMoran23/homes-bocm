-- Revisión previa al lanzamiento (PR #1205), tercera parte: resúmenes por correo.
-- Cada correo lleva los 40 avisos más recientes; los anteriores se dan por
-- resumidos («y N más en el radar»), para que no se acumulen ni lleguen viejos.

CREATE OR REPLACE FUNCTION public.radar_envios_pendientes(p_forzar boolean DEFAULT false)
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
  SELECT COALESCE(jsonb_agg(jsonb_build_object(
    'cuenta', homes.radar_cuenta_json(c),
    'pendientes', (SELECT count(*) FROM homes.radar_aviso p WHERE p.user_id = c.user_id AND p.enviado_at IS NULL),
    'avisos', (SELECT jsonb_agg(jsonb_build_object(
        'id', a.id, 'motivo', a.motivo, 'creadoAt', a.creado_at,
        'busqueda', (SELECT b.nombre FROM homes.radar_busqueda b WHERE b.user_id = a.user_id AND b.id = a.busqueda_id),
        'evento', jsonb_build_object('tipo', e.tipo, 'detalle', e.detalle, 'hechoFecha', e.hecho_fecha),
        'tarjeta', (SELECT homes.radar_tarjeta(f) FROM homes.radar_ficha f WHERE f.id = a.proyecto_id)
      ) ORDER BY a.creado_at DESC, a.id DESC)
      FROM (SELECT * FROM homes.radar_aviso a0 WHERE a0.user_id = c.user_id AND a0.enviado_at IS NULL ORDER BY a0.creado_at DESC, a0.id DESC LIMIT 40) a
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

-- Tras enviar: los avisos pendientes hasta el más reciente incluido quedan resumidos.
CREATE OR REPLACE FUNCTION public.radar_avisos_cerrar(p_user uuid, p_hasta timestamptz)
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE n integer;
BEGIN
  UPDATE homes.radar_aviso SET enviado_at = now() WHERE user_id = p_user AND enviado_at IS NULL AND creado_at <= p_hasta;
  GET DIAGNOSTICS n = ROW_COUNT;
  RETURN n;
END;
$$;
REVOKE ALL ON FUNCTION public.radar_avisos_cerrar(uuid, timestamptz) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.radar_avisos_cerrar(uuid, timestamptz) TO service_role;
