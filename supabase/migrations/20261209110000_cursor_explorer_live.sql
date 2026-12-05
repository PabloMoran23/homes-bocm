BEGIN;
SET LOCAL lock_timeout = '3s';
SET LOCAL statement_timeout = '30s';

CREATE TABLE homes.proyecto_explorer_pendiente (
  proyecto_id text PRIMARY KEY REFERENCES homes.proyecto(id) ON DELETE CASCADE,
  pendiente_desde timestamptz,
  motivos integer NOT NULL CHECK (motivos BETWEEN 0 AND 15),
  fuente_revisada text
);
CREATE INDEX proyecto_explorer_pendiente_orden_idx
  ON homes.proyecto_explorer_pendiente (pendiente_desde, proyecto_id)
  WHERE pendiente_desde IS NOT NULL;
ALTER TABLE homes.proyecto_explorer_pendiente ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON homes.proyecto_explorer_pendiente FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON homes.proyecto_explorer_pendiente TO service_role;

CREATE FUNCTION homes.explorer_campos_proyecto(p homes.proyecto) RETURNS jsonb
LANGUAGE sql STABLE SET search_path = pg_catalog AS $$
  SELECT jsonb_build_array(p.denominacion, p.municipio, p.exp_numero_original,
    p.tipo_figura, p.tipo_legal, COALESCE(p.fase_normalizada, p.fase), p.fecha_aprob, p.infopublica_inicio, p.infopublica_fin,
    p.organo_tramitador, p.enlace, p.visor_url, p.bocm_primary_id, p.bocm_pub_date,
    p.bocm_title, p.bocm_pdf_url, p.bocm_fecha_acuerdo, p.bocm_promotor,
    COALESCE(p.num_viviendas_max, p.metric_num_viviendas_max, p.bocm_num_viviendas_max),
    COALESCE(p.sup_total_m2, p.metric_sup_total_m2, p.bocm_sup_total_m2),
    COALESCE(p.sup_edificable_m2, p.metric_sup_edificable_m2, p.bocm_sup_edificable_m2))
$$;

-- Exclude transport fields (id, ordering, fetch time, match score) and ignore
-- duplicates and order when fingerprinting evidence from the source tables.
CREATE FUNCTION homes.explorer_evidencia(tabla text, dato jsonb) RETURNS jsonb
LANGUAGE sql IMMUTABLE SET search_path = pg_catalog AS $$
  SELECT CASE tabla
    WHEN 'proyecto_documento' THEN jsonb_build_array(dato->'url', dato->'titulo',
      dato->'tipodoc_nti', dato->'fecha_documento')
    WHEN 'proyecto_tramite' THEN jsonb_build_array(dato->'fecha', dato->'tramite',
      dato->'organo', dato->'visor_url')
    WHEN 'proyecto_bocm_publicacion' THEN jsonb_build_array(dato->'bocm_id', dato->'pub_date',
      dato->'title', dato->'tipo_instrumento', dato->'nombre_sector', dato->'procedimiento_expediente')
  END
$$;

CREATE FUNCTION homes.explorer_huella(project text) RETURNS text
LANGUAGE sql STABLE SET search_path = pg_catalog AS $$
  SELECT md5(jsonb_build_array(homes.explorer_campos_proyecto(p),
    (SELECT jsonb_agg(DISTINCT e.dato ORDER BY e.dato)
       FROM homes.proyecto_documento d
       CROSS JOIN LATERAL (VALUES (homes.explorer_evidencia('proyecto_documento', to_jsonb(d)))) e(dato)
       WHERE d.proyecto_id = p.id),
    (SELECT jsonb_agg(DISTINCT e.dato ORDER BY e.dato)
       FROM homes.proyecto_tramite t
       CROSS JOIN LATERAL (VALUES (homes.explorer_evidencia('proyecto_tramite', to_jsonb(t)))) e(dato)
       WHERE t.proyecto_id = p.id),
    (SELECT jsonb_agg(DISTINCT e.dato ORDER BY e.dato)
       FROM homes.proyecto_bocm_publicacion b
       CROSS JOIN LATERAL (VALUES (homes.explorer_evidencia('proyecto_bocm_publicacion', to_jsonb(b)))) e(dato)
       WHERE b.proyecto_id = p.id))::text)
  FROM homes.proyecto p WHERE p.id = project
$$;

CREATE FUNCTION homes.explorer_encolar(ids text[], motivo integer) RETURNS void
LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog AS $$
  INSERT INTO homes.proyecto_explorer_pendiente AS q (proyecto_id, pendiente_desde, motivos)
  SELECT p.id, statement_timestamp(), motivo
  FROM homes.proyecto p WHERE p.id = ANY(ids)
  ORDER BY p.id
  ON CONFLICT (proyecto_id) DO UPDATE SET
    pendiente_desde = COALESCE(q.pendiente_desde, EXCLUDED.pendiente_desde),
    motivos = q.motivos | EXCLUDED.motivos
$$;

CREATE FUNCTION homes.explorer_encolar_proyecto() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
BEGIN
  IF TG_OP = 'INSERT' OR homes.explorer_campos_proyecto(NEW) IS DISTINCT FROM homes.explorer_campos_proyecto(OLD) THEN
    PERFORM homes.explorer_encolar(ARRAY[NEW.id], 1);
  END IF;
  RETURN NULL;
END
$$;

CREATE TRIGGER explorer_proyecto_alta AFTER INSERT ON homes.proyecto
FOR EACH ROW EXECUTE FUNCTION homes.explorer_encolar_proyecto();
CREATE TRIGGER explorer_proyecto_cambio AFTER UPDATE OF denominacion, municipio, exp_numero_original,
  tipo_figura, tipo_legal, fase, fase_normalizada, fecha_aprob, infopublica_inicio, infopublica_fin, organo_tramitador, enlace,
  visor_url, bocm_primary_id, bocm_pub_date, bocm_title, bocm_pdf_url, bocm_fecha_acuerdo, bocm_promotor,
  num_viviendas_max, metric_num_viviendas_max, bocm_num_viviendas_max,
  sup_total_m2, metric_sup_total_m2, bocm_sup_total_m2,
  sup_edificable_m2, metric_sup_edificable_m2, bocm_sup_edificable_m2 ON homes.proyecto
FOR EACH ROW EXECUTE FUNCTION homes.explorer_encolar_proyecto();

CREATE FUNCTION homes.explorer_encolar_hijas() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
DECLARE
  ids text[];
BEGIN
  IF TG_OP = 'INSERT' THEN
    SELECT array_agg(DISTINCT proyecto_id) INTO ids FROM explorer_nuevas;
  ELSIF TG_OP = 'DELETE' THEN
    SELECT array_agg(DISTINCT proyecto_id) INTO ids FROM explorer_anteriores;
  ELSE
    WITH nuevas AS (
      SELECT n.proyecto_id, homes.explorer_evidencia(TG_TABLE_NAME, to_jsonb(n)) AS dato FROM explorer_nuevas n
    ), anteriores AS (
      SELECT a.proyecto_id, homes.explorer_evidencia(TG_TABLE_NAME, to_jsonb(a)) AS dato FROM explorer_anteriores a
    ), cambios AS (
      (SELECT * FROM nuevas EXCEPT SELECT * FROM anteriores)
      UNION ALL
      (SELECT * FROM anteriores EXCEPT SELECT * FROM nuevas)
    )
    SELECT array_agg(DISTINCT proyecto_id) INTO ids FROM cambios;
  END IF;
  IF ids IS NOT NULL THEN
    PERFORM homes.explorer_encolar(ids, TG_ARGV[0]::integer);
  END IF;
  RETURN NULL;
END
$$;

DO $$
DECLARE
  hija text;
  motivo integer := 2;
BEGIN
  FOREACH hija IN ARRAY ARRAY['proyecto_documento', 'proyecto_tramite', 'proyecto_bocm_publicacion'] LOOP
    EXECUTE format('CREATE TRIGGER explorer_fuente_insert AFTER INSERT ON homes.%I
      REFERENCING NEW TABLE AS explorer_nuevas FOR EACH STATEMENT EXECUTE FUNCTION homes.explorer_encolar_hijas(%L)', hija, motivo);
    EXECUTE format('CREATE TRIGGER explorer_fuente_update AFTER UPDATE ON homes.%I
      REFERENCING OLD TABLE AS explorer_anteriores NEW TABLE AS explorer_nuevas
      FOR EACH STATEMENT EXECUTE FUNCTION homes.explorer_encolar_hijas(%L)', hija, motivo);
    EXECUTE format('CREATE TRIGGER explorer_fuente_delete AFTER DELETE ON homes.%I
      REFERENCING OLD TABLE AS explorer_anteriores FOR EACH STATEMENT EXECUTE FUNCTION homes.explorer_encolar_hijas(%L)', hija, motivo);
    motivo := motivo * 2;
  END LOOP;
END
$$;

REVOKE ALL ON FUNCTION homes.explorer_campos_proyecto(homes.proyecto), homes.explorer_evidencia(text,jsonb),
  homes.explorer_huella(text), homes.explorer_encolar(text[],integer), homes.explorer_encolar_proyecto(),
  homes.explorer_encolar_hijas() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION homes.explorer_campos_proyecto(homes.proyecto), homes.explorer_evidencia(text,jsonb),
  homes.explorer_huella(text) TO service_role;

-- Arranque acotado: altas de los últimos 7 días que todavía no tienen investigación.
INSERT INTO homes.proyecto_explorer_pendiente (proyecto_id, pendiente_desde, motivos)
SELECT p.id, p.inserted_at, 1
FROM homes.proyecto p
WHERE p.inserted_at >= now() - interval '7 days'
  AND NOT EXISTS (SELECT 1 FROM homes.proyecto_investigacion_actual i WHERE i.proyecto_id = p.id)
ORDER BY p.id;

-- Record each successful save in the same transaction. The historical table
-- remains untouched by the migration; the view only joins Explorer's new saves.
CREATE TABLE homes.proyecto_explorer_guardado (
  investigacion_id bigint PRIMARY KEY REFERENCES homes.proyecto_investigacion(id) ON DELETE CASCADE,
  tipo text NOT NULL CHECK (tipo IN ('alta', 'actualizacion'))
);
ALTER TABLE homes.proyecto_explorer_guardado ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON homes.proyecto_explorer_guardado FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON homes.proyecto_explorer_guardado TO service_role;

CREATE VIEW homes.cursor_explorer_guardados_diarios WITH (security_invoker = true) AS
SELECT (i.investigado_at AT TIME ZONE 'Europe/Madrid')::date AS dia,
  count(*) AS guardados,
  count(*) FILTER (WHERE g.tipo = 'alta') AS altas,
  count(*) FILTER (WHERE g.tipo = 'actualizacion') AS actualizaciones,
  count(DISTINCT i.proyecto_id) AS proyectos
FROM homes.proyecto_explorer_guardado g
JOIN homes.proyecto_investigacion i ON i.id = g.investigacion_id
GROUP BY 1;
REVOKE ALL ON homes.cursor_explorer_guardados_diarios FROM PUBLIC, anon, authenticated;
GRANT SELECT ON homes.cursor_explorer_guardados_diarios TO service_role;
COMMIT;
