-- Crons de snapshots más ligeros y sin pisarse.
--
-- 1. refresh-portal-snapshots pasa de :07 y :37 a una vez por hora (:07). Los
--    datos solo cambian con las cargas (municipios cada 2 h, Madrid semanal),
--    y la página cachea 10 minutos: media hora más de frescura no aporta.
-- 2. refresh-map-card-snapshots pasa de :15 a :27, para no arrancar mientras
--    termina el de :07. Deja de calcular web_summary: ninguna página lo lee
--    (load-summary.ts y /api/dominio/summary no se usan); la fila existente
--    se conserva para quien llame a homes.web_summary().
-- 3. refresh-bocm-madrid-snapshot se desprograma: su único lector es
--    /api/dominio/projects-madrid, que solo usa MadridBocmExplorer, un
--    componente que ninguna página monta. La fila se conserva.
--    Sin cláusula SET statement_timeout: no rearma el temporizador de la
--    sentencia que llama a la función; manda el límite del rol (2 min).
-- 4. Los dos snapshots comparten un candado: si uno sigue en marcha cuando
--    toca el otro, el segundo se salta esa pasada en vez de competir por
--    CPU y disco.

CREATE OR REPLACE FUNCTION homes.refresh_map_card_snapshots()
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
BEGIN
  INSERT INTO homes.portal_snapshot (name, payload, refreshed_at)
  VALUES ('list_sigma_map_cards', homes.compute_list_sigma_map_cards(), clock_timestamp())
  ON CONFLICT (name) DO UPDATE
    SET payload = EXCLUDED.payload,
        refreshed_at = EXCLUDED.refreshed_at;
END;
$$;
REVOKE ALL ON FUNCTION homes.refresh_map_card_snapshots() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION homes.refresh_map_card_snapshots() TO service_role;

DO $$
BEGIN
  PERFORM cron.unschedule(jobid) FROM cron.job
  WHERE jobname IN ('refresh-portal-snapshots', 'refresh-map-card-snapshots', 'refresh-bocm-madrid-snapshot');

  -- pg_try_advisory_xact_lock en el WHERE: sin candado no se llama a la
  -- función y la pasada termina al instante.
  PERFORM cron.schedule('refresh-portal-snapshots', '7 * * * *',
    'SELECT homes.refresh_portal_snapshots() WHERE pg_try_advisory_xact_lock(85120261205)');
  PERFORM cron.schedule('refresh-map-card-snapshots', '27 * * * *',
    'SELECT homes.refresh_map_card_snapshots() WHERE pg_try_advisory_xact_lock(85120261205)');
EXCEPTION WHEN undefined_function OR invalid_schema_name THEN
  RAISE WARNING 'pg_cron no disponible: programar a mano los snapshots';
END $$;
