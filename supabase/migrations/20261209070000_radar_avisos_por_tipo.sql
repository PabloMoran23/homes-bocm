-- Radar: avisos de todos los tipos de registro (después de 20261209060000 y de su carga).
-- Cada búsqueda guardada decide qué tipos avisan: sin tocar el filtro, operaciones urbanísticas y
-- licencias u obras (radar_buscar con operacion); con «tipos», los marcados. La cartera avisa siempre.
-- Orden: analisis/tipo/subir.py → analisis/tipo/sembrar_estado.py → esta migración.

BEGIN;
SET LOCAL statement_timeout = '110s';

-- Estado inicial, sin eventos, de los expedientes que aún no lo tienen (antes solo se seguían los
-- es_urbanismo). Lo normal es que analisis/tipo/sembrar_estado.py ya lo haya hecho por tandas.
INSERT INTO homes.radar_estado (proyecto_id, reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor)
SELECT f.id, f.reglas, f.etapa, f.hito, f.hito_fecha, f.viviendas, GREATEST(f.superficie_m2, f.edificabilidad_m2), f.tiene_promotor
FROM homes.radar_indice i
JOIN homes.radar_ficha f ON f.id = i.id
WHERE i.expediente AND NOT EXISTS (SELECT 1 FROM homes.radar_estado s WHERE s.proyecto_id = i.id)
ON CONFLICT (proyecto_id) DO NOTHING;

CREATE OR REPLACE FUNCTION homes.radar_eventos(p_ids text[])
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_eventos integer := 0;
  v_recientes date := current_date - 90;
BEGIN
  -- Sin referencia (primera vez): fijarla sin avisar.
  IF NOT EXISTS (SELECT 1 FROM homes.radar_estado LIMIT 1) THEN
    INSERT INTO homes.radar_estado (proyecto_id, reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor)
    SELECT id, reglas, etapa, hito, hito_fecha, viviendas, GREATEST(superficie_m2, edificabilidad_m2), tiene_promotor
    FROM homes.radar_ficha WHERE clase = 'operacion' AND principal;
    RETURN 0;
  END IF;
  IF p_ids IS NULL OR cardinality(p_ids) = 0 THEN RETURN 0; END IF;

  DROP TABLE IF EXISTS radar_actual;
  CREATE TEMP TABLE radar_actual ON COMMIT DROP AS
  SELECT id AS proyecto_id, reglas, etapa, hito, hito_fecha, viviendas,
    GREATEST(superficie_m2, edificabilidad_m2) AS superficie_m2, tiene_promotor
  FROM homes.radar_ficha
  WHERE id = ANY (p_ids) AND clase = 'operacion' AND principal;

  INSERT INTO homes.radar_evento (proyecto_id, tipo, detalle, hecho_fecha, notificable)
  SELECT a.proyecto_id, 'nueva_operacion',
    jsonb_build_object('etapa', a.etapa, 'hito', a.hito), a.hito_fecha,
    COALESCE(a.hito_fecha >= v_recientes, false)
  FROM radar_actual a
  LEFT JOIN homes.radar_estado s ON s.proyecto_id = a.proyecto_id
  WHERE s.proyecto_id IS NULL
  UNION ALL
  SELECT a.proyecto_id, 'nuevo_hito',
    jsonb_build_object('antes', s.hito, 'antesFecha', s.hito_fecha, 'despues', a.hito), a.hito_fecha,
    a.hito_fecha >= v_recientes
  FROM radar_actual a
  JOIN homes.radar_estado s ON s.proyecto_id = a.proyecto_id
  WHERE a.hito_fecha > COALESCE(s.hito_fecha, '-infinity'::date)
  UNION ALL
  SELECT a.proyecto_id, 'avance_etapa',
    jsonb_build_object('antes', s.etapa, 'despues', a.etapa), a.hito_fecha,
    COALESCE(a.hito_fecha >= v_recientes, false)
  FROM radar_actual a
  JOIN homes.radar_estado s ON s.proyecto_id = a.proyecto_id
  WHERE homes.radar_etapa_orden(a.etapa) > COALESCE(homes.radar_etapa_orden(s.etapa), 0)
  UNION ALL
  SELECT a.proyecto_id, 'nuevo_dato', jsonb_build_object('campo', d.campo, 'valor', d.valor), a.hito_fecha, true
  FROM radar_actual a
  JOIN homes.radar_estado s ON s.proyecto_id = a.proyecto_id
  CROSS JOIN LATERAL (VALUES
    ('viviendas', to_jsonb(a.viviendas), a.viviendas IS NOT NULL AND s.viviendas IS NULL),
    ('superficie', to_jsonb(a.superficie_m2), a.superficie_m2 IS NOT NULL AND s.superficie_m2 IS NULL),
    ('promotor', to_jsonb(true), a.tiene_promotor AND NOT s.tiene_promotor)
  ) AS d(campo, valor, nuevo)
  WHERE d.nuevo;
  GET DIAGNOSTICS v_eventos = ROW_COUNT;

  INSERT INTO homes.radar_estado AS s (proyecto_id, reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor)
  SELECT proyecto_id, reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor FROM radar_actual
  ON CONFLICT (proyecto_id) DO UPDATE SET
    etapa = EXCLUDED.etapa, hito = EXCLUDED.hito, hito_fecha = EXCLUDED.hito_fecha,
    viviendas = EXCLUDED.viviendas, superficie_m2 = EXCLUDED.superficie_m2,
    tiene_promotor = EXCLUDED.tiene_promotor, visto_at = now()
  WHERE (s.etapa, s.hito, s.hito_fecha, s.viviendas, s.superficie_m2, s.tiene_promotor)
    IS DISTINCT FROM (EXCLUDED.etapa, EXCLUDED.hito, EXCLUDED.hito_fecha, EXCLUDED.viviendas, EXCLUDED.superficie_m2, EXCLUDED.tiene_promotor);
  RETURN v_eventos;
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_eventos(text[]) FROM PUBLIC, anon, authenticated;
COMMIT;
