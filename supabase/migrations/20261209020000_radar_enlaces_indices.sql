-- Índices parciales para que el comprobador de enlaces de Radar
-- (radar_fuentes/enlaces.py) lea los enlaces `preview-document` sin recorrer
-- tablas grandes (homes.proyecto ocupa 2,1 GB y proyecto_dato_extra 261 MB).
-- Cada índice guarda unos cientos o miles de filas.
--
-- CONCURRENTLY no admite transacción: aplicar por el pooler de sesión (puerto
-- 5432) en autocommit, con `SET statement_timeout = '15min'` antes y
-- `RESET statement_timeout` después, y comprobar `pg_index.indisvalid`.
-- Las consultas del comprobador repiten literalmente estos predicados.

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_homes_proyecto_enlace_preview
  ON homes.proyecto (id)
  WHERE (enlace LIKE '%/preview-document/%' OR visor_url LIKE '%/preview-document/%');

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_homes_proy_dato_url_preview
  ON homes.proyecto_dato_extra (id)
  WHERE (publicable AND fuente_url LIKE '%/preview-document/%');

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_homes_proy_hallazgo_url_preview
  ON homes.proyecto_hallazgo (id)
  WHERE (publicable AND fuente_url LIKE '%/preview-document/%');
