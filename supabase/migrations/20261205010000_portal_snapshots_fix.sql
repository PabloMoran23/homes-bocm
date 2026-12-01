-- Portal snapshots: stop reading the TOASTed raw_features_json on every scan.
--
-- Since homes.activate_entity_policy_prepared() ran on 2026-11-30 (~14:00 UTC)
-- entity_policy_config.active = true, so the `NOT active` short-circuit in
-- homes.proyecto_actividad no longer applies and every full scan of the view
-- evaluates raw_features_json->'_entity_policy'->'active'->>... for all ~88k
-- rows. raw_features_json averages ~9 KB compressed and lives in a 1.9 GB TOAST
-- relation (shared_buffers 224 MB), so each compute_* scan became disk-bound
-- (pg_stat_activity: IO/DataFileRead for the whole run) and the cron jobs hit
-- the 120 s timeout.
--
-- Fix: a tiny partial index whose predicate is exactly the active H01 filter,
-- and a view that answers the filter with an index-only probe on that index
-- (hashed for full scans, per-row for point lookups) instead of detoasting.
-- Columns, order and semantics of homes.proyecto_actividad are unchanged; when
-- entity_policy_config.version differs from the literal below the view falls
-- back to the original jsonb predicate, so a future policy stays correct (only
-- slower) until this index/literal is updated for it.
--
-- APPLY IN TWO STEPS, OFF-PEAK (avoid :07/:15/:37 cron minutes):
--   1. The CREATE INDEX CONCURRENTLY must run outside a transaction block
--      (psql autocommit, one statement). It reads the TOAST once or twice
--      (~same IO as one failing refresh). If it fails it leaves an INVALID
--      index: DROP INDEX CONCURRENTLY it and retry.
--   2. Check it is valid (pg_index.indisvalid) BEFORE replacing the view;
--      the view rewrite is a fast catalog change.

SET statement_timeout = '15min';

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_homes_proyecto_actividad_h01
  ON homes.proyecto (id)
  WHERE (raw_features_json->'_entity_policy'->'active'->>'activity_eligible') = 'true'
    AND (raw_features_json->'_entity_policy'->'active'->>'entity_type') = ANY (ARRAY['expediente','actuacion'])
    AND (raw_features_json->'_entity_policy'->'active'->>'version') = 'h01-v3-5c35bf508856'
    AND COALESCE(bocm_es_relevante, true);

RESET statement_timeout;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_index
    WHERE indexrelid = to_regclass('homes.idx_homes_proyecto_actividad_h01')
      AND indisvalid AND indisready
  ) THEN
    RAISE EXCEPTION 'idx_homes_proyecto_actividad_h01 missing or invalid; view left unchanged';
  END IF;
END $$;

-- The EXISTS inside the CASE is planned as an AlternativeSubPlan: hashed
-- (index-only scan of the partial index, built once) for full scans, per-row
-- index-only probe for single-id lookups. The partial predicate implies all
-- jsonb quals, so raw_features_json is never fetched on the fast path.
CREATE OR REPLACE VIEW homes.proyecto_actividad AS
SELECT p.* FROM homes.proyecto p
WHERE NOT (SELECT active FROM homes.entity_policy_config WHERE singleton) OR (
  CASE
    WHEN (SELECT version FROM homes.entity_policy_config WHERE singleton) = 'h01-v3-5c35bf508856'
    THEN EXISTS (
      SELECT 1 FROM homes.proyecto a
      WHERE a.id = p.id
        AND (a.raw_features_json->'_entity_policy'->'active'->>'activity_eligible') = 'true'
        AND (a.raw_features_json->'_entity_policy'->'active'->>'entity_type') = ANY (ARRAY['expediente','actuacion'])
        AND (a.raw_features_json->'_entity_policy'->'active'->>'version') = 'h01-v3-5c35bf508856'
        AND COALESCE(a.bocm_es_relevante, true))
    ELSE
      p.raw_features_json->'_entity_policy'->'active'->>'activity_eligible' = 'true'
      AND p.raw_features_json->'_entity_policy'->'active'->>'entity_type' IN ('expediente','actuacion')
      AND p.raw_features_json->'_entity_policy'->'active'->>'version' = (SELECT version FROM homes.entity_policy_config WHERE singleton)
      AND COALESCE(p.bocm_es_relevante, true)
  END
  AND NOT EXISTS (
    SELECT 1 FROM homes.entity_reprocess_queue q
    WHERE q.entity_table = 'proyecto' AND q.entity_id = p.id::text AND q.reason = 'source_change'));

-- Verify after applying (plain EXPLAIN, no execution):
--   EXPLAIN SELECT count(*) FROM homes.proyecto_actividad;
-- must show "hashed SubPlan" -> "Index Only Scan using idx_homes_proyecto_actividad_h01"
-- and no raw_features_json in the Seq Scan filter's fast branch.
