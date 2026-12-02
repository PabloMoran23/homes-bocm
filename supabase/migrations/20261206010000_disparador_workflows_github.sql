-- Los workflows programados de GitHub se lanzan desde pg_cron.
--
-- El `schedule` de GitHub es «best effort»: del 11 al 29/11 lanzó entre 2 y 4
-- de las 6 corridas diarias de Refresh municipios, siempre con retraso, y desde
-- el 1/12 02:19 UTC dejó de lanzar ninguna (11 seguidas) sin incidencia abierta.
-- Un workflow_dispatch manual arrancaba en segundos. pg_cron sí es puntual, así
-- que aquí se pide a la API de GitHub un workflow_dispatch a cada hora, con
-- pg_net, y los workflows ya no llevan `schedule`.
--
-- Token: un fine-grained PAT con acceso solo a PabloMoran23/homes-bocm y
-- permiso «Actions: Read and write», guardado en Vault (no en esta migración):
--   SELECT vault.create_secret('<token>', 'github_dispatch_token',
--                              'Lanzar workflows de homes-bocm desde pg_cron');
-- Sin token no se lanza nada y queda anotado en homes.github_disparo.

CREATE EXTENSION IF NOT EXISTS pg_net;

CREATE TABLE IF NOT EXISTS homes.github_disparo (
  id bigserial PRIMARY KEY,
  workflow text NOT NULL,
  request_id bigint,
  pedido_at timestamptz NOT NULL DEFAULT now(),
  status_code integer,
  error text,
  comprobado_at timestamptz
);
CREATE INDEX IF NOT EXISTS github_disparo_pendiente
  ON homes.github_disparo (pedido_at) WHERE comprobado_at IS NULL;
ALTER TABLE homes.github_disparo ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON homes.github_disparo FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION homes.github_disparar(p_workflow text, p_inputs jsonb DEFAULT '{}'::jsonb)
RETURNS bigint
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
  token text;
  rid bigint;
  cuerpo jsonb := jsonb_build_object('ref', 'main');
BEGIN
  IF p_workflow !~ '^[a-z0-9-]+\.yml$' THEN
    RAISE EXCEPTION 'Workflow no válido: %', p_workflow;
  END IF;
  SELECT decrypted_secret INTO token FROM vault.decrypted_secrets
  WHERE name = 'github_dispatch_token' LIMIT 1;
  IF token IS NULL OR token = '' THEN
    -- Se anota (sin excepción, que desharía la fila) para que la alerta lo vea.
    INSERT INTO homes.github_disparo (workflow, error, comprobado_at)
    VALUES (p_workflow, 'falta el secreto github_dispatch_token en Vault', now());
    RAISE WARNING 'Falta el secreto github_dispatch_token en Vault: % no se ha lanzado', p_workflow;
    RETURN NULL;
  END IF;
  IF p_inputs <> '{}'::jsonb THEN
    cuerpo := cuerpo || jsonb_build_object('inputs', p_inputs);
  END IF;
  -- pg_net encola la petición y la envía al confirmar la transacción.
  rid := net.http_post(
    url := 'https://api.github.com/repos/PabloMoran23/homes-bocm/actions/workflows/' || p_workflow || '/dispatches',
    body := cuerpo,
    headers := jsonb_build_object(
      'Authorization', 'Bearer ' || token,
      'Accept', 'application/vnd.github+json',
      'X-GitHub-Api-Version', '2022-11-28',
      'User-Agent', 'homes-pg-cron',
      'Content-Type', 'application/json'),
    timeout_milliseconds := 15000);
  INSERT INTO homes.github_disparo (workflow, request_id) VALUES (p_workflow, rid);
  RETURN rid;
END $$;
REVOKE ALL ON FUNCTION homes.github_disparar(text, jsonb) FROM PUBLIC, anon, authenticated;

-- Anota la respuesta de GitHub (2xx = lanzado; hoy responde 204). pg_net guarda las respuestas
-- unas 6 horas: esta anotación corre cada hora.
CREATE OR REPLACE FUNCTION homes.github_disparo_comprobar()
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
  n integer;
BEGIN
  UPDATE homes.github_disparo d
  SET status_code = r.status_code,
      error = CASE
        WHEN r.id IS NULL THEN 'sin respuesta de pg_net'
        WHEN r.timed_out THEN 'timeout'
        WHEN r.error_msg IS NOT NULL THEN r.error_msg
        WHEN r.status_code IS NULL OR r.status_code NOT BETWEEN 200 AND 299 THEN coalesce(left(r.content, 300), 'sin cuerpo')
      END,
      comprobado_at = now()
  FROM homes.github_disparo d2
  LEFT JOIN net._http_response r ON r.id = d2.request_id
  WHERE d.id = d2.id
    AND d.comprobado_at IS NULL
    AND d.pedido_at < now() - interval '2 minutes'
    -- Una respuesta que aún no ha llegado se espera hasta 1 hora.
    AND (r.id IS NOT NULL OR d.pedido_at < now() - interval '1 hour');
  GET DIAGNOSTICS n = ROW_COUNT;
  DELETE FROM homes.github_disparo WHERE pedido_at < now() - interval '90 days';
  RETURN n;
END $$;
REVOKE ALL ON FUNCTION homes.github_disparo_comprobar() FROM PUBLIC, anon, authenticated;

-- Falla (y queda en cron.job_run_details como «failed») cada hora mientras haya
-- algún lanzamiento fallido en las últimas 24 horas: un solo aviso se perdería. Solo lee: la anotación de
-- arriba ya está confirmada aunque esta falle.
CREATE OR REPLACE FUNCTION homes.github_disparo_alerta()
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
  malos text;
BEGIN
  SELECT string_agg(workflow || ' ' || to_char(pedido_at, 'DD/MM HH24:MI') || ' (' ||
                    coalesce(status_code::text, '-') || ': ' || error || ')', '; ')
  INTO malos
  FROM homes.github_disparo
  WHERE comprobado_at > now() - interval '24 hours' AND error IS NOT NULL;
  IF malos IS NOT NULL THEN
    RAISE EXCEPTION 'GitHub no aceptó: %', malos;
  END IF;
  RETURN 0;
END $$;
REVOKE ALL ON FUNCTION homes.github_disparo_alerta() FROM PUBLIC, anon, authenticated;

DO $$
BEGIN
  PERFORM cron.unschedule(jobid) FROM cron.job WHERE jobname IN (
    'gh-refresh-municipios', 'gh-radar-fuentes', 'gh-refresh-web-data',
    'gh-refresh-web-data-17', 'gh-disparo-comprobar', 'gh-disparo-alerta');
  -- Mismas horas que tenían los `schedule` de los workflows.
  PERFORM cron.schedule('gh-refresh-municipios', '41 */2 * * *',
    $c$SELECT homes.github_disparar('refresh-municipios.yml')$c$);
  PERFORM cron.schedule('gh-radar-fuentes', '53 5 * * *',
    $c$SELECT homes.github_disparar('radar-fuentes.yml')$c$);
  PERFORM cron.schedule('gh-refresh-web-data', '23 1 * * 1',
    $c$SELECT homes.github_disparar('refresh-web-data.yml')$c$);
  PERFORM cron.schedule('gh-refresh-web-data-17', '23 1 17 * *',
    $c$SELECT homes.github_disparar('refresh-web-data.yml')$c$);
  PERFORM cron.schedule('gh-disparo-comprobar', '50 * * * *',
    'SELECT homes.github_disparo_comprobar()');
  PERFORM cron.schedule('gh-disparo-alerta', '52 * * * *',
    'SELECT homes.github_disparo_alerta()');
EXCEPTION WHEN undefined_function OR invalid_schema_name THEN
  RAISE WARNING 'pg_cron no disponible: lanzar los workflows a mano';
END $$;
