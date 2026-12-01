-- Revierte 20261125140000_radar_licencias.sql (NO es una migración: ejecutar a mano solo si hace falta).
-- Deja el catálogo del radar como estaba: solo planeamiento.
BEGIN;
SELECT cron.unschedule('refresh-radar-licencia');
DROP FUNCTION IF EXISTS homes.radar_detalle(text);
DROP FUNCTION IF EXISTS homes.radar_tarjeta(homes.radar_ficha);
DROP VIEW IF EXISTS homes.radar_ficha;
ALTER MATERIALIZED VIEW homes.radar_ficha_plan RENAME TO radar_ficha;
-- Después, volver a crear desde 20261124190000_radar_ficha.sql (sin el DROP/CREATE de la vista):
--   homes.refresh_radar_ficha(), homes.radar_tarjeta(homes.radar_ficha), homes.radar_detalle(text)
--   y los GRANT/REVOKE correspondientes.
DROP FUNCTION IF EXISTS homes.refresh_radar_licencia();
DROP FUNCTION IF EXISTS homes.radar_licencia_tipo_madrid(text);
DROP FUNCTION IF EXISTS homes.radar_licencia_tipos_madrid();
DROP FUNCTION IF EXISTS homes.radar_licencia_tipo_texto(text);
DROP TABLE IF EXISTS homes.radar_licencia;
COMMIT;
