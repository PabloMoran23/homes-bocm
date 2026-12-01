-- Etiquetas de contenido del radar: qué se hace, tipo de vivienda, promotor y señales.
-- Generado por analisis/etiquetas/generar_migracion.py.
--
-- Las reglas viven en analisis/etiquetas/reglas.py, que clasifica en bloque en
-- local y genera homes.radar_etiquetas_de (misma lógica en SQL) para las fichas
-- nuevas o cambiadas. Así la base solo etiqueta lo que entra por la cola.
--
--   * homes.radar_etiqueta: etiquetas por ficha (planeamiento, licencia, anuncio).
--   * homes.radar_etiquetar(ids): recalcula las de esas fichas (lecturas por índice).
--   * homes.radar_indice.etiquetas + índice GIN; las fichas «hace:no_urbanistico»
--     dejan de contar como operación (actas, empleo, fiestas, decretos ajenos…).
--   * homes.radar_buscar: filtros hace / vivienda / quien / senal y etiquetas en la tarjeta.
--   * homes.radar_cache_opciones(): opciones de filtros, con recuento por etiqueta.

{{REGLAS}}
REVOKE ALL ON FUNCTION homes.radar_etiquetas_de(text, text, text, text[], double precision, boolean, text, text, text, text[]) FROM PUBLIC, anon, authenticated;

CREATE TABLE IF NOT EXISTS homes.radar_etiqueta (
  id text PRIMARY KEY,
  etiquetas text[] NOT NULL DEFAULT '{}',
  actualizado_at timestamptz NOT NULL DEFAULT now()
);
REVOKE ALL ON homes.radar_etiqueta FROM PUBLIC, anon, authenticated;
GRANT SELECT ON homes.radar_etiqueta TO service_role;

ALTER TABLE homes.radar_indice ADD COLUMN IF NOT EXISTS etiquetas text[] NOT NULL DEFAULT '{}';

-- Etiqueta unas fichas leyendo solo sus filas (por clave primaria / índice).
CREATE OR REPLACE FUNCTION homes.radar_etiquetar(p_ids text[])
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_n integer;
BEGIN
  IF COALESCE(cardinality(p_ids), 0) = 0 THEN RETURN 0; END IF;
  WITH calc AS (
    SELECT p.id, homes.radar_etiquetas_de('planeamiento', p.titulo, p.instrumento, p.usos, p.viviendas, p.es_urbanismo,
      i.resumen, d.objeto, d.cifras, d.promotores) AS etiquetas
    FROM homes.radar_ficha_plan p
    LEFT JOIN homes.proyecto_investigacion i ON i.id = p.inv_id
    LEFT JOIN LATERAL (
      SELECT string_agg(x.valor, ' ' ORDER BY x.id) FILTER (WHERE x.bloque = 'programa' OR homes.radar_norm(x.etiqueta) ~ '^(objeto|actividad|contenido)') AS objeto,
             string_agg(x.etiqueta || ' ' || x.valor, ' ' ORDER BY x.id) FILTER (WHERE x.bloque IN ('cifras', 'programa')) AS cifras,
             array_agg(x.valor ORDER BY x.id) FILTER (WHERE x.bloque = 'actores' AND x.clave = 'promotor') AS promotores
      FROM homes.proyecto_dato_extra x
      WHERE x.investigacion_id = p.inv_id AND x.bloque IN ('programa', 'cifras', 'actores') AND x.publicable
    ) d ON true
    WHERE p.id = ANY (p_ids)
    UNION ALL
    SELECT a.id, homes.radar_etiquetas_de('anuncio', a.titulo, a.instrumento, a.usos, a.viviendas, NULL, a.buscar, NULL, NULL, NULL)
    FROM homes.radar_anuncio a WHERE a.id = ANY (p_ids)
    UNION ALL
    SELECT l.id, homes.radar_etiquetas_de('licencia', l.titulo, NULL, l.usos, l.viviendas, NULL, NULL, NULL, NULL, NULL)
    FROM homes.radar_licencia l WHERE l.id = ANY (p_ids)
  ), w AS (
    INSERT INTO homes.radar_etiqueta AS e (id, etiquetas, actualizado_at)
    SELECT id, etiquetas, now() FROM calc
    ON CONFLICT (id) DO UPDATE SET etiquetas = EXCLUDED.etiquetas, actualizado_at = now()
    WHERE e.etiquetas IS DISTINCT FROM EXCLUDED.etiquetas
    RETURNING 1
  )
  SELECT count(*) INTO v_n FROM w;
  -- Los anuncios marcan que se han revisado aunque no cambien sus etiquetas.
  UPDATE homes.radar_etiqueta e SET actualizado_at = now()
  FROM homes.radar_anuncio a WHERE a.id = e.id AND e.id = ANY (p_ids) AND e.actualizado_at < a.generado_at;
  RETURN v_n;
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_etiquetar(text[]) FROM PUBLIC, anon, authenticated;

-- Anuncios nuevos o cambiados desde su última etiqueta (la tabla es pequeña).
CREATE OR REPLACE FUNCTION homes.radar_anuncios_sin_etiquetar()
RETURNS text[]
LANGUAGE sql
STABLE
SET search_path = homes, pg_catalog
AS $$
  SELECT COALESCE(array_agg(a.id), '{}') FROM homes.radar_anuncio a
  LEFT JOIN homes.radar_etiqueta e ON e.id = a.id
  WHERE e.id IS NULL OR e.actualizado_at < a.generado_at;
$$;
REVOKE ALL ON FUNCTION homes.radar_anuncios_sin_etiquetar() FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION homes.radar_cache_opciones()
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
BEGIN
{{CACHE}}END;
$$;
REVOKE ALL ON FUNCTION homes.radar_cache_opciones() FROM PUBLIC, anon, authenticated;

{{SINC}}REVOKE ALL ON FUNCTION homes.radar_indice_sincronizar(text[], text[]) FROM PUBLIC, anon, authenticated;

{{BUSCAR}}

CREATE OR REPLACE FUNCTION homes.radar_refrescar()
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_ids text[];
BEGIN
  v_ids := homes.radar_plan_actualizar(false);
  PERFORM homes.refresh_radar_anuncio();
  PERFORM homes.radar_etiquetar(v_ids || homes.radar_anuncios_sin_etiquetar());
  RETURN homes.radar_indice_sincronizar(v_ids, ARRAY['anuncio']);
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_refrescar() FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION homes.radar_refrescar_todo()
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_ids text[];
BEGIN
  v_ids := homes.radar_plan_actualizar(true);
  PERFORM homes.refresh_radar_anuncio();
  PERFORM homes.radar_etiquetar(v_ids || homes.radar_anuncios_sin_etiquetar());
  RETURN homes.radar_indice_sincronizar(v_ids);
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_refrescar_todo() FROM PUBLIC, anon, authenticated;

DO $cron$
BEGIN
  PERFORM cron.alter_job(jobid,
    command := 'SET statement_timeout = ''10min''; SELECT homes.refresh_radar_licencia(); SELECT homes.radar_etiquetar(ARRAY(SELECT l.id FROM homes.radar_licencia l WHERE NOT EXISTS (SELECT 1 FROM homes.radar_etiqueta e WHERE e.id = l.id))); SELECT homes.radar_indice_sincronizar(''{}''::text[], ARRAY[''licencia''])')
  FROM cron.job WHERE jobname = 'refresh-radar-licencia';
EXCEPTION WHEN OTHERS THEN
  RAISE WARNING 'radar cron not updated: %', SQLERRM;
END
$cron$;

-- La carga inicial de etiquetas se hace desde local (analisis/etiquetas/subir.py),
-- que después rellena radar_indice.etiquetas por tandas, crea el índice GIN y
-- recalcula la caché.
