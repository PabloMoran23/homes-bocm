-- Retención de la analítica: 12 meses (lo que promete /legal/privacidad,
-- «registros técnicos y de uso, un máximo de doce meses»), en pg_cron.
--
-- Antes la borraba a 90 días un cron de Vercel (/api/analytics/retention) con
-- un cliente que corta a los 4 s: si el DELETE tardaba más, fallaba sin aviso.
-- Ahora el borrado vive en la base, una vez al mes, por tandas pequeñas.
--
-- Los límites de peticiones ya los limpia homes_analytics_ingest en cada
-- llamada; aquí no hace falta.

CREATE OR REPLACE FUNCTION homes.analytics_retencion()
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
  borradas integer := 0;
  n integer;
  -- Tope de tiempo propio: un SET statement_timeout dentro de la función no
  -- rearma el temporizador de la sentencia que la llama (pg_cron o la RPC).
  limite timestamptz := clock_timestamp() + interval '45 seconds';
BEGIN
  LOOP
    DELETE FROM public.homes_analytics_events
    WHERE ctid IN (
      SELECT ctid FROM public.homes_analytics_events
      WHERE received_at < now() - interval '12 months'
      LIMIT 5000
    );
    GET DIAGNOSTICS n = ROW_COUNT;
    borradas := borradas + n;
    EXIT WHEN n < 5000 OR borradas >= 200000 OR clock_timestamp() > limite;
  END LOOP;
  RETURN borradas;
END $$;

REVOKE ALL ON FUNCTION homes.analytics_retencion() FROM PUBLIC, anon, authenticated;

-- La RPC antigua sigue existiendo por compatibilidad, con el mismo plazo.
CREATE OR REPLACE FUNCTION public.homes_analytics_cleanup(p_key text)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM homes_analytics_private.config WHERE key_hash = encode(extensions.digest(p_key, 'sha256'), 'hex')) THEN
    RAISE EXCEPTION 'Unauthorized' USING errcode = '42501';
  END IF;
  PERFORM homes.analytics_retencion();
END $$;

-- Los informes antiguos (sustituidos por homes_analytics_dashboard y sin uso en
-- la web) borraban a 90 días cada vez que se llamaban.
DROP FUNCTION IF EXISTS public.homes_analytics_report(text, integer, text);
DROP FUNCTION IF EXISTS public.homes_analytics_report_filtered(text, integer, text, text);

DO $$
BEGIN
  PERFORM cron.unschedule(jobid) FROM cron.job WHERE jobname = 'analytics-retencion';
  -- Día 3 de cada mes, 02:23 UTC: fuera de las horas en que corren las cargas.
  PERFORM cron.schedule('analytics-retencion', '23 2 3 * *', 'SELECT homes.analytics_retencion()');
EXCEPTION WHEN undefined_function OR invalid_schema_name THEN
  RAISE WARNING 'pg_cron no disponible: programar a mano SELECT homes.analytics_retencion()';
END $$;

NOTIFY pgrst, 'reload schema';
