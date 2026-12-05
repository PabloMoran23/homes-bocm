BEGIN;
SET LOCAL lock_timeout = '3s';
SET LOCAL statement_timeout = '30s';

-- Keep the existing announcement backlog outside the continuous workflow.
ALTER TABLE homes.anuncio ADD COLUMN explorer_seguimiento boolean NOT NULL DEFAULT false;
ALTER TABLE homes.anuncio ALTER COLUMN explorer_seguimiento SET DEFAULT true;

CREATE TABLE homes.anuncio_explorer_revision (
  anuncio_id text PRIMARY KEY REFERENCES homes.anuncio(id) ON DELETE CASCADE,
  encolado_at timestamptz NOT NULL DEFAULT now(),
  reservado_at timestamptz,
  vence_at timestamptz,
  token uuid,
  revision_at timestamptz,
  fuente_revisada text,
  resultado jsonb,
  proyecto_id text REFERENCES homes.proyecto(id) ON DELETE SET NULL
);
CREATE INDEX anuncio_explorer_proyecto_idx ON homes.anuncio_explorer_revision (proyecto_id)
  WHERE proyecto_id IS NOT NULL;
ALTER TABLE homes.anuncio_explorer_revision ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON homes.anuncio_explorer_revision FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE ON homes.anuncio_explorer_revision TO service_role;

CREATE FUNCTION homes.explorer_anuncio_huella(a homes.anuncio) RETURNS text
LANGUAGE sql STABLE SET search_path = pg_catalog AS $$
  SELECT md5(jsonb_build_array(a.municipio_slug, a.url, a.titulo, a.descripcion, a.expediente,
    a.procedimiento, a.categoria, a.clase, a.fecha_publicacion, a.fecha_fin)::text)
$$;

CREATE FUNCTION homes.explorer_anuncio_proyecto(a homes.anuncio) RETURNS text
LANGUAGE sql STABLE SET search_path = pg_catalog AS $$
  SELECT CASE WHEN count(*) = 1 THEN min(p.id) END
  FROM homes.proyecto p
  WHERE p.municipio_slug = a.municipio_slug AND NULLIF(btrim(a.expediente), '') IS NOT NULL
    AND upper(btrim(a.expediente)) IN (upper(btrim(p.exp_numero_original)),
        upper(btrim(p.expediente_grupo)), upper(btrim(p.bocm_procedimiento_expediente)))
$$;

CREATE FUNCTION homes.explorer_anuncios_encolar() RETURNS void
LANGUAGE sql SET search_path = pg_catalog AS $$
  INSERT INTO homes.anuncio_explorer_revision (anuncio_id, encolado_at)
  SELECT a.id, a.first_seen_at FROM homes.anuncio a JOIN homes.radar_anuncio r ON r.id = 'anu-' || a.id
  WHERE a.first_seen_at >= now() - interval '7 days' AND a.explorer_seguimiento AND a.retirado_at IS NULL
    AND (
      a.fecha_publicacion IS NULL
      OR (a.fecha_fin IS NULL AND (
        a.clase IN ('contratacion_licitacion', 'enajenacion_patrimonio')
        OR concat_ws(' ', a.titulo, a.descripcion, a.procedimiento) ~*
          'informaci[oó]n? p[uú]blica|exposici[oó]n? p[uú]blica|alegaci[oó]n(es)?|al·legacions|subasta|plazo de presentaci[oó]n'
      ))
      OR homes.explorer_anuncio_proyecto(a) IS NOT NULL
    )
  ON CONFLICT (anuncio_id) DO NOTHING
$$;

-- Keep an attributed date through another download of the same official notice.
-- An actual source date or a changed document always takes precedence.
CREATE FUNCTION homes.explorer_conservar_fecha_anuncio() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
DECLARE
  verificado jsonb;
BEGIN
  IF (NEW.url, NEW.titulo, NEW.descripcion, NEW.expediente, NEW.documento_id)
      IS DISTINCT FROM (OLD.url, OLD.titulo, OLD.descripcion, OLD.expediente, OLD.documento_id) THEN
    RETURN NEW;
  END IF;
  SELECT r.resultado INTO verificado FROM homes.anuncio_explorer_revision r WHERE r.anuncio_id = OLD.id;
  IF NEW.fecha_publicacion IS NULL AND OLD.fecha_publicacion::text = verificado->>'fecha_publicacion' THEN
    NEW.fecha_publicacion := OLD.fecha_publicacion;
  END IF;
  IF NEW.fecha_fin IS NULL AND OLD.fecha_fin::text = verificado->>'fecha_fin' THEN
    NEW.fecha_fin := OLD.fecha_fin;
  END IF;
  RETURN NEW;
END
$$;
CREATE TRIGGER explorer_conservar_fecha_anuncio BEFORE UPDATE OF fecha_publicacion, fecha_fin ON homes.anuncio
FOR EACH ROW WHEN (NEW.fecha_publicacion IS NULL OR NEW.fecha_fin IS NULL)
EXECUTE FUNCTION homes.explorer_conservar_fecha_anuncio();

ALTER TABLE homes.proyecto_explorer_pendiente DROP CONSTRAINT proyecto_explorer_pendiente_motivos_check;
ALTER TABLE homes.proyecto_explorer_pendiente ADD CHECK (motivos BETWEEN 0 AND 31);

-- Preserve the existing fingerprint for projects that have no linked announcements.
ALTER FUNCTION homes.explorer_huella(text) RENAME TO explorer_huella_proyecto;
CREATE FUNCTION homes.explorer_huella(project text) RETURNS text
LANGUAGE sql STABLE SET search_path = pg_catalog AS $$
  SELECT CASE WHEN avisos.datos IS NULL THEN base.huella ELSE md5(base.huella || avisos.datos::text) END
  FROM (SELECT homes.explorer_huella_proyecto(project) AS huella) base
  CROSS JOIN LATERAL (
    SELECT jsonb_agg(jsonb_build_array(r.anuncio_id, r.resultado->>'hito',
      r.resultado->>'fuente_url', r.resultado->>'extracto', r.resultado->>'hecho_fecha',
      r.resultado->>'fecha_publicacion', r.resultado->>'fecha_fin') ORDER BY r.anuncio_id) AS datos
    FROM homes.anuncio_explorer_revision r WHERE r.proyecto_id = project
  ) avisos
$$;

CREATE VIEW homes.cursor_explorer_anuncios_diarios WITH (security_invoker = true) AS
SELECT (revision_at AT TIME ZONE 'Europe/Madrid')::date AS dia,
  count(*) AS revisados,
  sum((resultado->>'fechas_anadidas')::integer) AS fechas_anadidas,
  count(*) FILTER (WHERE proyecto_id IS NOT NULL) AS vinculados
FROM homes.anuncio_explorer_revision WHERE revision_at IS NOT NULL GROUP BY 1;

REVOKE ALL ON FUNCTION homes.explorer_anuncio_huella(homes.anuncio), homes.explorer_anuncio_proyecto(homes.anuncio),
  homes.explorer_anuncios_encolar(), homes.explorer_conservar_fecha_anuncio(), homes.explorer_huella(text)
FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION homes.explorer_anuncio_huella(homes.anuncio), homes.explorer_anuncio_proyecto(homes.anuncio),
  homes.explorer_anuncios_encolar(), homes.explorer_huella(text) TO service_role;
GRANT EXECUTE ON FUNCTION homes.explorer_encolar(text[],integer) TO service_role;
REVOKE ALL ON homes.cursor_explorer_anuncios_diarios FROM PUBLIC, anon, authenticated;
GRANT SELECT ON homes.cursor_explorer_anuncios_diarios TO service_role;
GRANT UPDATE (fecha_fin, hito_fecha) ON homes.radar_anuncio TO service_role;

SELECT homes.explorer_anuncios_encolar();
COMMIT;
