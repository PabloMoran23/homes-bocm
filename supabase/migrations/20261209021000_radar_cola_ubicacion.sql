-- Radar: la cola de recálculo vigila la procedencia de la ubicación.
--
-- Desde 20261209010000, ubicacion_exacta depende de proyecto.coord_source y
-- proyecto.has_geometry, y el punto de las fichas aproximadas, de
-- homes.municipio.lat/lng (fichas sin coordenadas y tope de 20 km). Antes, un
-- cambio solo en esas columnas no encolaba la ficha y conservaba el valor viejo.
--   * radar_cola_encolar: añade coord_source y has_geometry a la comparación
--     de proyecto, y una rama para municipio (solo si cambian lat/lng; usa el
--     índice idx_homes_proyecto_municipio_slug).
--   * Disparador por sentencia en homes.municipio (UPDATE).
-- No recalcula nada por sí sola.
-- Antes de aplicar, comprobar la base (versión de prod del 5-dic-2026):
--   md5(pg_get_functiondef('homes.radar_cola_encolar'::regproc)) = 0eac58209842987c681d326588c4490c

CREATE OR REPLACE FUNCTION homes.radar_cola_encolar()
 RETURNS trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'homes', 'pg_catalog'
AS $function$
BEGIN
  BEGIN
    IF TG_TABLE_NAME = 'proyecto' AND TG_OP = 'UPDATE' THEN
      INSERT INTO homes.radar_cola (proyecto_id)
      SELECT DISTINCT n.id FROM cambios n JOIN antes o ON o.id = n.id
      WHERE (o.denominacion, o.bocm_title, o.municipio, o.municipio_slug, o.lat, o.lng, o.centroid_lat, o.centroid_lng, o.tipo_figura, o.figura_codigo, o.tipo_legal, o.fase_normalizada, o.enlace, o.visor_url, o.bocm_pdf_url, o.bocm_promotor, o.fecha_aprob, o.bocm_pub_date, o.coord_source, o.has_geometry) IS DISTINCT FROM (n.denominacion, n.bocm_title, n.municipio, n.municipio_slug, n.lat, n.lng, n.centroid_lat, n.centroid_lng, n.tipo_figura, n.figura_codigo, n.tipo_legal, n.fase_normalizada, n.enlace, n.visor_url, n.bocm_pdf_url, n.bocm_promotor, n.fecha_aprob, n.bocm_pub_date, n.coord_source, n.has_geometry)
      ON CONFLICT DO NOTHING;
    ELSIF TG_TABLE_NAME = 'municipio' THEN
      -- El centro del municipio es el punto de las fichas sin ubicación y el
      -- tope de 20 km de las aproximadas: si cambia, recalcular sus proyectos.
      INSERT INTO homes.radar_cola (proyecto_id)
      SELECT p.id FROM homes.proyecto p
      WHERE p.municipio_slug IN (
        SELECT n.slug FROM cambios n JOIN antes o ON o.slug = n.slug
        WHERE (o.lat, o.lng) IS DISTINCT FROM (n.lat, n.lng))
      ON CONFLICT DO NOTHING;
    ELSIF TG_TABLE_NAME = 'proyecto' THEN
      INSERT INTO homes.radar_cola (proyecto_id) SELECT DISTINCT id FROM cambios WHERE id IS NOT NULL ON CONFLICT DO NOTHING;
    ELSIF TG_TABLE_NAME = 'proyecto_tramite' AND TG_OP = 'UPDATE' THEN
      -- Solo si cambian fecha, trámite u orden (lo que usa la ficha).
      INSERT INTO homes.radar_cola (proyecto_id)
      SELECT DISTINCT d.proyecto_id FROM (
        (SELECT proyecto_id, fecha, tramite, orden FROM cambios EXCEPT ALL SELECT proyecto_id, fecha, tramite, orden FROM antes)
        UNION ALL
        (SELECT proyecto_id, fecha, tramite, orden FROM antes EXCEPT ALL SELECT proyecto_id, fecha, tramite, orden FROM cambios)
      ) d WHERE d.proyecto_id IS NOT NULL
      ON CONFLICT DO NOTHING;
    ELSIF TG_TABLE_NAME IN ('proyecto_tramite', 'proyecto_investigacion_actual') THEN
      INSERT INTO homes.radar_cola (proyecto_id) SELECT DISTINCT proyecto_id FROM cambios WHERE proyecto_id IS NOT NULL ON CONFLICT DO NOTHING;
    ELSIF TG_TABLE_NAME = 'proyecto_investigacion' THEN
      INSERT INTO homes.radar_cola (proyecto_id)
      SELECT DISTINCT a.proyecto_id FROM homes.proyecto_investigacion_actual a JOIN cambios c ON c.id = a.investigacion_id
      ON CONFLICT DO NOTHING;
    ELSIF TG_TABLE_NAME = 'proyecto_dato_extra' THEN
      INSERT INTO homes.radar_cola (proyecto_id)
      SELECT DISTINCT a.proyecto_id FROM homes.proyecto_investigacion_actual a
      WHERE a.investigacion_id IN (SELECT DISTINCT investigacion_id FROM cambios)
      ON CONFLICT DO NOTHING;
    ELSIF TG_TABLE_NAME = 'asunto' THEN
      INSERT INTO homes.radar_cola (proyecto_id)
      SELECT DISTINCT a.proyecto_id FROM homes.proyecto_investigacion_actual a
      JOIN homes.proyecto_investigacion i ON i.id = a.investigacion_id
      WHERE i.asunto_id IN (SELECT id FROM cambios)
      ON CONFLICT DO NOTHING;
    END IF;
  EXCEPTION WHEN OTHERS THEN
    RAISE WARNING 'radar_cola_encolar (%, %): %', TG_TABLE_NAME, TG_OP, SQLERRM;
  END;
  RETURN NULL;
END;
$function$;

DROP TRIGGER IF EXISTS radar_cola_upd ON homes.municipio;
CREATE TRIGGER radar_cola_upd AFTER UPDATE ON homes.municipio
  REFERENCING OLD TABLE AS antes NEW TABLE AS cambios
  FOR EACH STATEMENT EXECUTE FUNCTION homes.radar_cola_encolar();
