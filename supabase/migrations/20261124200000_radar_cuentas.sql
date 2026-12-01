-- Radar: cuentas, planes de pago, búsquedas, cartera y avisos.
--
-- Las tablas viven en `homes` y solo las toca el servidor de la web con la
-- clave de servicio, a través de funciones `public.radar_*` que anon y
-- authenticated no pueden ejecutar. El servidor verifica la sesión de Supabase
-- Auth y pasa el user_id; los límites de cada plan se aplican en el servidor
-- (web/lib/radar-plans.ts). Stripe es la fuente de verdad del plan pagado.
-- Sustituye a las migraciones de piloto 20261123090000 y 20261124100000, que
-- nunca se aplicaron.

CREATE TABLE IF NOT EXISTS homes.radar_cuenta (
  user_id uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  email text NOT NULL,
  plan text NOT NULL DEFAULT 'gratis' CHECK (plan IN ('gratis', 'local', 'profesional', 'empresa')),
  estado text NOT NULL DEFAULT 'activa' CHECK (estado IN ('activa', 'prueba', 'impago', 'cancelada')),
  periodo_fin timestamptz,
  stripe_customer_id text UNIQUE,
  stripe_subscription_id text,
  zonas jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(zonas) = 'array' AND jsonb_array_length(zonas) <= 60),
  aviso_frecuencia text NOT NULL DEFAULT 'semanal' CHECK (aviso_frecuencia IN ('nunca', 'semanal', 'diaria', 'inmediata')),
  ultimo_envio_at timestamptz,
  baja_token uuid NOT NULL DEFAULT gen_random_uuid() UNIQUE,
  creado_at timestamptz NOT NULL DEFAULT now(),
  actualizado_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS homes.radar_busqueda (
  user_id uuid NOT NULL REFERENCES homes.radar_cuenta(user_id) ON DELETE CASCADE,
  id text NOT NULL CHECK (length(id) BETWEEN 1 AND 100),
  nombre text NOT NULL CHECK (length(btrim(nombre)) BETWEEN 1 AND 80),
  filtros jsonb NOT NULL CHECK (jsonb_typeof(filtros) = 'object' AND octet_length(filtros::text) <= 5000),
  avisar boolean NOT NULL DEFAULT true,
  creado_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, id)
);

CREATE TABLE IF NOT EXISTS homes.radar_seguimiento (
  user_id uuid NOT NULL REFERENCES homes.radar_cuenta(user_id) ON DELETE CASCADE,
  proyecto_id text NOT NULL CHECK (length(proyecto_id) BETWEEN 1 AND 200),
  etapa text NOT NULL CHECK (etapa IN ('Por revisar', 'Investigar', 'Contactar', 'En conversación', 'Descartada')),
  nota text NOT NULL DEFAULT '' CHECK (length(nota) <= 4000),
  proximo_paso text NOT NULL DEFAULT '' CHECK (length(proximo_paso) <= 500),
  fecha_objetivo date,
  actualizado_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, proyecto_id)
);

-- Un aviso = un evento del radar que interesa a una cuenta (por su cartera o
-- por una búsqueda guardada). enviado_at se rellena al mandarlo por correo.
CREATE TABLE IF NOT EXISTS homes.radar_aviso (
  id bigserial PRIMARY KEY,
  user_id uuid NOT NULL REFERENCES homes.radar_cuenta(user_id) ON DELETE CASCADE,
  evento_id bigint NOT NULL REFERENCES homes.radar_evento(id) ON DELETE CASCADE,
  proyecto_id text NOT NULL,
  motivo text NOT NULL CHECK (motivo IN ('cartera', 'busqueda')),
  busqueda_id text,
  creado_at timestamptz NOT NULL DEFAULT now(),
  enviado_at timestamptz,
  leido_at timestamptz,
  UNIQUE (user_id, evento_id)
);
CREATE INDEX IF NOT EXISTS radar_aviso_pendiente ON homes.radar_aviso (user_id) WHERE enviado_at IS NULL;
CREATE INDEX IF NOT EXISTS radar_aviso_usuario ON homes.radar_aviso (user_id, creado_at DESC);

CREATE TABLE IF NOT EXISTS homes.radar_envio (
  id bigserial PRIMARY KEY,
  user_id uuid NOT NULL REFERENCES homes.radar_cuenta(user_id) ON DELETE CASCADE,
  enviado_at timestamptz NOT NULL DEFAULT now(),
  avisos integer NOT NULL,
  ok boolean NOT NULL,
  error text
);

-- Hasta qué evento se han calculado los avisos.
CREATE TABLE IF NOT EXISTS homes.radar_cursor (
  nombre text PRIMARY KEY,
  valor bigint NOT NULL
);

REVOKE ALL ON homes.radar_cuenta, homes.radar_busqueda, homes.radar_seguimiento, homes.radar_aviso,
  homes.radar_envio, homes.radar_cursor FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON homes.radar_cuenta, homes.radar_busqueda, homes.radar_seguimiento,
  homes.radar_aviso, homes.radar_envio, homes.radar_cursor TO service_role;

-- Búsqueda paginada (zonaProvincias / zonaMunicipios limitan a la zona contratada). p: {q, provincia, municipio, etapa, uso, instrumento,
-- alcance: novedades|operaciones|archivo, desde, hasta, minViviendas,
-- minSuperficie, conPromotor, conUbicacion, ids[], orden, pagina, porPagina, mapa}.
CREATE OR REPLACE FUNCTION homes.radar_buscar(p jsonb)
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
SET statement_timeout = '30s'
AS $$
  WITH params AS (
    SELECT
      COALESCE(NULLIF(p->>'alcance', ''), 'novedades') AS alcance,
      NULLIF(p->>'provincia', '') AS provincia,
      NULLIF(p->>'municipio', '') AS municipio,
      NULLIF(p->>'etapa', '') AS etapa,
      NULLIF(p->>'uso', '') AS uso,
      NULLIF(p->>'instrumento', '') AS instrumento,
      homes.radar_fecha(p->>'desde') AS desde,
      homes.radar_fecha(p->>'hasta') AS hasta,
      CASE WHEN p->>'minViviendas' ~ '^\d{1,9}$' THEN (p->>'minViviendas')::numeric END AS min_viviendas,
      CASE WHEN p->>'minSuperficie' ~ '^\d{1,9}$' THEN (p->>'minSuperficie')::numeric END AS min_superficie,
      COALESCE((p->>'conPromotor')::boolean, false) AS con_promotor,
      COALESCE((p->>'conUbicacion')::boolean, false) AS con_ubicacion,
      CASE WHEN jsonb_typeof(p->'ids') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'ids')) END AS ids,
      CASE WHEN jsonb_typeof(p->'zonaProvincias') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'zonaProvincias')) END AS zona_provincias,
      CASE WHEN jsonb_typeof(p->'zonaMunicipios') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'zonaMunicipios')) END AS zona_municipios,
      ARRAY(
        SELECT w FROM regexp_split_to_table(
          translate(lower(left(COALESCE(p->>'q', ''), 200)), 'áéíóúàèìòùäëïöüâêîôûñç', 'aeiouaeiouaeiouaeiounc'), '\s+') AS w
        WHERE length(w) > 0
      ) AS palabras,
      COALESCE(NULLIF(p->>'orden', ''), 'reciente') AS orden,
      GREATEST(COALESCE(CASE WHEN p->>'pagina' ~ '^\d{1,6}$' THEN (p->>'pagina')::int END, 1), 1) AS pagina,
      LEAST(GREATEST(COALESCE(CASE WHEN p->>'porPagina' ~ '^\d{1,5}$' THEN (p->>'porPagina')::int END, 25), 1), 5000) AS por_pagina,
      COALESCE((p->>'mapa')::boolean, false) AS mapa
  ),
  base AS (
    SELECT f.id, f.titulo, f.provincia, f.municipio, f.municipio_slug, f.lat, f.lng, f.ubicacion_exacta, f.etapa, f.viviendas, f.superficie_m2, f.edificabilidad_m2, f.tiene_promotor, f.hito_fecha, f.completitud
    FROM homes.radar_ficha f, params x
    WHERE (x.ids IS NULL OR f.id = ANY (x.ids))
      AND (x.ids IS NOT NULL OR x.alcance = 'archivo' OR (f.es_urbanismo AND f.clase = 'operacion' AND f.principal))
      AND (x.ids IS NOT NULL OR x.alcance <> 'novedades' OR f.hito_fecha >= current_date - 365)
      AND (x.zona_provincias IS NULL AND x.zona_municipios IS NULL
        OR f.provincia = ANY (COALESCE(x.zona_provincias, '{}')) OR f.municipio_slug = ANY (COALESCE(x.zona_municipios, '{}')))
      AND (x.provincia IS NULL OR f.provincia = x.provincia)
      AND (x.municipio IS NULL OR f.municipio_slug = x.municipio)
      AND (x.uso IS NULL OR x.uso = ANY (f.usos))
      AND (x.instrumento IS NULL OR f.instrumento = x.instrumento)
      AND (x.desde IS NULL OR f.hito_fecha >= x.desde)
      AND (x.hasta IS NULL OR f.hito_fecha <= x.hasta)
      AND (x.min_viviendas IS NULL OR f.viviendas >= x.min_viviendas)
      AND (x.min_superficie IS NULL OR GREATEST(f.superficie_m2, f.edificabilidad_m2) >= x.min_superficie)
      AND (NOT x.con_promotor OR f.tiene_promotor)
      AND (NOT x.con_ubicacion OR f.ubicacion_exacta)
      AND NOT EXISTS (SELECT 1 FROM unnest(x.palabras) w WHERE position(w IN f.buscar) = 0)
  ),
  filtrado AS (
    SELECT b.* FROM base b, params x WHERE x.etapa IS NULL OR b.etapa = x.etapa
  ),
  pagina_ids AS (
    SELECT f.id, f.viviendas, f.superficie_m2, f.edificabilidad_m2, f.completitud, f.titulo, f.hito_fecha
    FROM filtrado f, params x
    ORDER BY
      CASE WHEN x.orden = 'viviendas' THEN f.viviendas END DESC NULLS LAST,
      CASE WHEN x.orden = 'superficie' THEN GREATEST(f.superficie_m2, f.edificabilidad_m2) END DESC NULLS LAST,
      CASE WHEN x.orden = 'completitud' THEN f.completitud END DESC NULLS LAST,
      CASE WHEN x.orden = 'nombre' THEN f.titulo END ASC,
      f.hito_fecha DESC NULLS LAST, f.completitud DESC, f.id
    OFFSET ((SELECT pagina FROM params) - 1) * (SELECT por_pagina FROM params)
    LIMIT (SELECT por_pagina FROM params)
  ),
  pagina AS (
    SELECT rf AS ficha, row_number() OVER (ORDER BY
      CASE WHEN x.orden = 'viviendas' THEN o.viviendas END DESC NULLS LAST,
      CASE WHEN x.orden = 'superficie' THEN GREATEST(o.superficie_m2, o.edificabilidad_m2) END DESC NULLS LAST,
      CASE WHEN x.orden = 'completitud' THEN o.completitud END DESC NULLS LAST,
      CASE WHEN x.orden = 'nombre' THEN o.titulo END ASC,
      o.hito_fecha DESC NULLS LAST, o.completitud DESC, o.id) AS ord
    FROM pagina_ids o
    JOIN homes.radar_ficha rf ON rf.id = o.id, params x
  )
  SELECT jsonb_build_object(
    'total', (SELECT count(*) FROM filtrado),
    'pagina', (SELECT pagina FROM params),
    'porPagina', (SELECT por_pagina FROM params),
    'filas', COALESCE((SELECT jsonb_agg(homes.radar_tarjeta(pg.ficha) ORDER BY pg.ord) FROM pagina pg), '[]'::jsonb),
    'etapas', COALESCE((SELECT jsonb_object_agg(etapa, n) FROM (SELECT etapa, count(*) n FROM base GROUP BY etapa) e), '{}'::jsonb),
    'resumen', (SELECT jsonb_build_object(
      'municipios', count(DISTINCT municipio_slug),
      'conViviendas', count(*) FILTER (WHERE viviendas IS NOT NULL),
      'viviendas', COALESCE(sum(viviendas), 0),
      'conPromotor', count(*) FILTER (WHERE tiene_promotor),
      'ubicadas', count(*) FILTER (WHERE lat IS NOT NULL)
    ) FROM filtrado),
    'puntos', CASE WHEN (SELECT mapa FROM params) THEN COALESCE((
      SELECT jsonb_agg(jsonb_build_object('id', m.id, 'titulo', m.titulo, 'lat', m.lat, 'lng', m.lng,
        'etapa', m.etapa, 'exacta', m.ubicacion_exacta, 'municipio', m.municipio, 'viviendas', m.viviendas))
      FROM (SELECT * FROM filtrado WHERE lat IS NOT NULL ORDER BY ubicacion_exacta DESC, hito_fecha DESC NULLS LAST LIMIT 2500) m
    ), '[]'::jsonb) END
  );
$$;


-- ---------------------------------------------------------------------------
-- Funciones del servidor (solo service_role).
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION homes.radar_cuenta_json(c homes.radar_cuenta)
RETURNS jsonb
LANGUAGE sql
STABLE
SET search_path = homes, pg_catalog
AS $$
  SELECT jsonb_build_object(
    'userId', c.user_id, 'email', c.email, 'plan', c.plan, 'estado', c.estado, 'periodoFin', c.periodo_fin,
    'stripeCustomerId', c.stripe_customer_id, 'stripeSubscriptionId', c.stripe_subscription_id,
    'zonas', c.zonas, 'avisoFrecuencia', c.aviso_frecuencia, 'ultimoEnvioAt', c.ultimo_envio_at,
    'bajaToken', c.baja_token,
    'avisosSinLeer', (SELECT count(*) FROM homes.radar_aviso a WHERE a.user_id = c.user_id AND a.leido_at IS NULL)
  );
$$;

-- Devuelve la cuenta, creándola en plan gratis la primera vez.
CREATE OR REPLACE FUNCTION public.radar_cuenta(p_user uuid, p_email text)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE c homes.radar_cuenta;
BEGIN
  INSERT INTO homes.radar_cuenta (user_id, email) VALUES (p_user, lower(p_email))
  ON CONFLICT (user_id) DO UPDATE SET email = EXCLUDED.email
    WHERE homes.radar_cuenta.email IS DISTINCT FROM EXCLUDED.email
  RETURNING * INTO c;
  IF c.user_id IS NULL THEN SELECT * INTO c FROM homes.radar_cuenta WHERE user_id = p_user; END IF;
  RETURN homes.radar_cuenta_json(c);
END;
$$;

-- Preferencias del usuario (zonas, frecuencia de avisos). El servidor valida
-- antes contra el plan.
CREATE OR REPLACE FUNCTION public.radar_cuenta_preferencias(p_user uuid, p jsonb)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE c homes.radar_cuenta;
BEGIN
  UPDATE homes.radar_cuenta SET
    zonas = COALESCE(p->'zonas', zonas),
    aviso_frecuencia = COALESCE(p->>'avisoFrecuencia', aviso_frecuencia),
    actualizado_at = now()
  WHERE user_id = p_user
  RETURNING * INTO c;
  RETURN homes.radar_cuenta_json(c);
END;
$$;

-- Estado de pago sincronizado desde Stripe.
CREATE OR REPLACE FUNCTION public.radar_cuenta_suscripcion(p_user uuid, p jsonb)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE c homes.radar_cuenta;
BEGIN
  UPDATE homes.radar_cuenta SET
    plan = COALESCE(p->>'plan', plan),
    estado = COALESCE(p->>'estado', estado),
    periodo_fin = CASE WHEN p ? 'periodoFin' THEN (p->>'periodoFin')::timestamptz ELSE periodo_fin END,
    stripe_customer_id = COALESCE(p->>'stripeCustomerId', stripe_customer_id),
    stripe_subscription_id = CASE WHEN p ? 'stripeSubscriptionId' THEN p->>'stripeSubscriptionId' ELSE stripe_subscription_id END,
    actualizado_at = now()
  WHERE user_id = p_user
  RETURNING * INTO c;
  RETURN homes.radar_cuenta_json(c);
END;
$$;

CREATE OR REPLACE FUNCTION public.radar_cuenta_por_cliente(p_customer text)
RETURNS uuid
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
  SELECT user_id FROM homes.radar_cuenta WHERE stripe_customer_id = p_customer;
$$;

-- Darse de baja de los avisos desde el enlace del correo.
CREATE OR REPLACE FUNCTION public.radar_baja(p_token uuid)
RETURNS text
LANGUAGE sql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
  UPDATE homes.radar_cuenta SET aviso_frecuencia = 'nunca', actualizado_at = now()
  WHERE baja_token = p_token
  RETURNING email;
$$;

-- Espacio de trabajo: búsquedas guardadas y cartera.
CREATE OR REPLACE FUNCTION public.radar_espacio(p_user uuid)
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
  SELECT jsonb_build_object(
    'busquedas', COALESCE((SELECT jsonb_agg(jsonb_build_object('id', b.id, 'name', b.nombre, 'filters', b.filtros, 'alerts', b.avisar) ORDER BY b.creado_at)
      FROM homes.radar_busqueda b WHERE b.user_id = p_user), '[]'::jsonb),
    'items', COALESCE((SELECT jsonb_agg(jsonb_build_object('opportunity_id', s.proyecto_id, 'stage', s.etapa, 'note', s.nota,
        'next_step', s.proximo_paso, 'due_date', s.fecha_objetivo) ORDER BY s.actualizado_at DESC)
      FROM homes.radar_seguimiento s WHERE s.user_id = p_user), '[]'::jsonb)
  );
$$;

-- Guardar con límite del plan: devuelve false si se superaría p_max.
CREATE OR REPLACE FUNCTION public.radar_busqueda_guardar(p_user uuid, p jsonb, p_max integer)
RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM homes.radar_busqueda WHERE user_id = p_user AND id = p->>'id')
     AND (SELECT count(*) FROM homes.radar_busqueda WHERE user_id = p_user) >= p_max THEN
    RETURN false;
  END IF;
  INSERT INTO homes.radar_busqueda (user_id, id, nombre, filtros, avisar)
  VALUES (p_user, p->>'id', btrim(p->>'name'), p->'filters', COALESCE((p->>'alerts')::boolean, true))
  ON CONFLICT (user_id, id) DO UPDATE SET nombre = EXCLUDED.nombre, filtros = EXCLUDED.filtros, avisar = EXCLUDED.avisar;
  RETURN true;
END;
$$;

CREATE OR REPLACE FUNCTION public.radar_busqueda_borrar(p_user uuid, p_id text)
RETURNS void
LANGUAGE sql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
  DELETE FROM homes.radar_busqueda WHERE user_id = p_user AND id = p_id;
$$;

CREATE OR REPLACE FUNCTION public.radar_seguimiento_guardar(p_user uuid, p jsonb, p_max integer)
RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM homes.radar_seguimiento WHERE user_id = p_user AND proyecto_id = p->>'opportunity_id')
     AND (SELECT count(*) FROM homes.radar_seguimiento WHERE user_id = p_user) >= p_max THEN
    RETURN false;
  END IF;
  INSERT INTO homes.radar_seguimiento (user_id, proyecto_id, etapa, nota, proximo_paso, fecha_objetivo)
  VALUES (p_user, p->>'opportunity_id', p->>'stage', COALESCE(p->>'note', ''), COALESCE(p->>'next_step', ''),
    NULLIF(p->>'due_date', '')::date)
  ON CONFLICT (user_id, proyecto_id) DO UPDATE SET etapa = EXCLUDED.etapa, nota = EXCLUDED.nota,
    proximo_paso = EXCLUDED.proximo_paso, fecha_objetivo = EXCLUDED.fecha_objetivo, actualizado_at = now();
  RETURN true;
END;
$$;

CREATE OR REPLACE FUNCTION public.radar_seguimiento_borrar(p_user uuid, p_id text)
RETURNS void
LANGUAGE sql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
  DELETE FROM homes.radar_seguimiento WHERE user_id = p_user AND proyecto_id = p_id;
$$;

-- Avisos de una cuenta, con la tarjeta de la operación.
CREATE OR REPLACE FUNCTION public.radar_avisos(p_user uuid, p_limite integer DEFAULT 100)
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
SET statement_timeout = '20s'
AS $$
  SELECT COALESCE(jsonb_agg(x.j ORDER BY x.creado_at DESC, x.id DESC), '[]'::jsonb)
  FROM (
    SELECT a.id, a.creado_at, jsonb_build_object(
      'id', a.id, 'motivo', a.motivo, 'busquedaId', a.busqueda_id,
      'busqueda', (SELECT b.nombre FROM homes.radar_busqueda b WHERE b.user_id = a.user_id AND b.id = a.busqueda_id),
      'creadoAt', a.creado_at, 'enviadoAt', a.enviado_at, 'leidoAt', a.leido_at,
      'evento', jsonb_build_object('tipo', e.tipo, 'detalle', e.detalle, 'hechoFecha', e.hecho_fecha, 'detectadoAt', e.detectado_at),
      'tarjeta', (SELECT homes.radar_tarjeta(f) FROM homes.radar_ficha f WHERE f.id = a.proyecto_id)
    ) AS j
    FROM homes.radar_aviso a
    JOIN homes.radar_evento e ON e.id = a.evento_id
    WHERE a.user_id = p_user
    ORDER BY a.creado_at DESC, a.id DESC
    LIMIT LEAST(GREATEST(p_limite, 1), 500)
  ) x;
$$;

CREATE OR REPLACE FUNCTION public.radar_avisos_leer(p_user uuid, p_ids bigint[])
RETURNS integer
LANGUAGE sql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
  WITH u AS (
    UPDATE homes.radar_aviso SET leido_at = now()
    WHERE user_id = p_user AND leido_at IS NULL AND (p_ids IS NULL OR id = ANY (p_ids))
    RETURNING 1
  )
  SELECT count(*)::int FROM u;
$$;

-- Cálculo de avisos (lo orquesta el servidor): eventos notificables nuevos
-- desde el cursor y cuentas que pueden recibirlos.
CREATE OR REPLACE FUNCTION public.radar_avisos_pendientes()
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
  SELECT jsonb_build_object(
    'desde', COALESCE((SELECT valor FROM homes.radar_cursor WHERE nombre = 'avisos'), 0),
    'eventos', COALESCE((SELECT jsonb_agg(jsonb_build_object('id', e.id, 'proyectoId', e.proyecto_id) ORDER BY e.id)
      FROM homes.radar_evento e
      WHERE e.notificable AND e.id > COALESCE((SELECT valor FROM homes.radar_cursor WHERE nombre = 'avisos'), 0)), '[]'::jsonb),
    'cuentas', COALESCE((SELECT jsonb_agg(jsonb_build_object(
        'userId', c.user_id, 'plan', c.plan, 'estado', c.estado, 'zonas', c.zonas,
        'cartera', (SELECT COALESCE(jsonb_agg(s.proyecto_id), '[]'::jsonb) FROM homes.radar_seguimiento s WHERE s.user_id = c.user_id),
        'busquedas', (SELECT COALESCE(jsonb_agg(jsonb_build_object('id', b.id, 'filters', b.filtros)), '[]'::jsonb)
          FROM homes.radar_busqueda b WHERE b.user_id = c.user_id AND b.avisar)))
      FROM homes.radar_cuenta c WHERE c.aviso_frecuencia <> 'nunca'), '[]'::jsonb)
  );
$$;

-- p: [{userId, eventoId, proyectoId, motivo, busquedaId}], p_hasta: nuevo cursor.
CREATE OR REPLACE FUNCTION public.radar_avisos_registrar(p jsonb, p_hasta bigint)
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE n integer;
BEGIN
  INSERT INTO homes.radar_aviso (user_id, evento_id, proyecto_id, motivo, busqueda_id)
  SELECT (r->>'userId')::uuid, (r->>'eventoId')::bigint, r->>'proyectoId', r->>'motivo', r->>'busquedaId'
  FROM jsonb_array_elements(p) r
  ON CONFLICT (user_id, evento_id) DO NOTHING;
  GET DIAGNOSTICS n = ROW_COUNT;
  INSERT INTO homes.radar_cursor (nombre, valor) VALUES ('avisos', p_hasta)
  ON CONFLICT (nombre) DO UPDATE SET valor = GREATEST(homes.radar_cursor.valor, EXCLUDED.valor);
  RETURN n;
END;
$$;

-- Cuentas a las que toca mandar correo (según frecuencia) con sus avisos sin enviar.
CREATE OR REPLACE FUNCTION public.radar_envios_pendientes(p_forzar boolean DEFAULT false)
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
SET statement_timeout = '30s'
AS $$
  SELECT COALESCE(jsonb_agg(jsonb_build_object(
    'cuenta', homes.radar_cuenta_json(c),
    'avisos', (SELECT jsonb_agg(jsonb_build_object(
        'id', a.id, 'motivo', a.motivo,
        'busqueda', (SELECT b.nombre FROM homes.radar_busqueda b WHERE b.user_id = a.user_id AND b.id = a.busqueda_id),
        'evento', jsonb_build_object('tipo', e.tipo, 'detalle', e.detalle, 'hechoFecha', e.hecho_fecha),
        'tarjeta', (SELECT homes.radar_tarjeta(f) FROM homes.radar_ficha f WHERE f.id = a.proyecto_id)
      ) ORDER BY a.creado_at, a.id)
      FROM homes.radar_aviso a JOIN homes.radar_evento e ON e.id = a.evento_id
      WHERE a.user_id = c.user_id AND a.enviado_at IS NULL)
  )), '[]'::jsonb)
  FROM homes.radar_cuenta c
  WHERE c.aviso_frecuencia <> 'nunca'
    AND EXISTS (SELECT 1 FROM homes.radar_aviso a WHERE a.user_id = c.user_id AND a.enviado_at IS NULL)
    AND (p_forzar
      OR c.aviso_frecuencia = 'inmediata'
      OR (c.aviso_frecuencia = 'diaria' AND COALESCE(c.ultimo_envio_at, '-infinity') < now() - interval '20 hours')
      OR (c.aviso_frecuencia = 'semanal' AND COALESCE(c.ultimo_envio_at, '-infinity') < now() - interval '6 days 20 hours'));
$$;

CREATE OR REPLACE FUNCTION public.radar_envio_registrar(p_user uuid, p_avisos bigint[], p_ok boolean, p_error text)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
BEGIN
  INSERT INTO homes.radar_envio (user_id, avisos, ok, error) VALUES (p_user, COALESCE(array_length(p_avisos, 1), 0), p_ok, p_error);
  IF p_ok THEN
    UPDATE homes.radar_aviso SET enviado_at = now() WHERE user_id = p_user AND id = ANY (p_avisos);
    UPDATE homes.radar_cuenta SET ultimo_envio_at = now() WHERE user_id = p_user;
  END IF;
END;
$$;

REVOKE ALL ON FUNCTION
  public.radar_cuenta(uuid, text), public.radar_cuenta_preferencias(uuid, jsonb), public.radar_cuenta_suscripcion(uuid, jsonb),
  public.radar_cuenta_por_cliente(text), public.radar_baja(uuid), public.radar_espacio(uuid),
  public.radar_busqueda_guardar(uuid, jsonb, integer), public.radar_busqueda_borrar(uuid, text),
  public.radar_seguimiento_guardar(uuid, jsonb, integer), public.radar_seguimiento_borrar(uuid, text),
  public.radar_avisos(uuid, integer), public.radar_avisos_leer(uuid, bigint[]),
  public.radar_avisos_pendientes(), public.radar_avisos_registrar(jsonb, bigint),
  public.radar_envios_pendientes(boolean), public.radar_envio_registrar(uuid, bigint[], boolean, text),
  homes.radar_cuenta_json(homes.radar_cuenta)
FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION
  public.radar_cuenta(uuid, text), public.radar_cuenta_preferencias(uuid, jsonb), public.radar_cuenta_suscripcion(uuid, jsonb),
  public.radar_cuenta_por_cliente(text), public.radar_baja(uuid), public.radar_espacio(uuid),
  public.radar_busqueda_guardar(uuid, jsonb, integer), public.radar_busqueda_borrar(uuid, text),
  public.radar_seguimiento_guardar(uuid, jsonb, integer), public.radar_seguimiento_borrar(uuid, text),
  public.radar_avisos(uuid, integer), public.radar_avisos_leer(uuid, bigint[]),
  public.radar_avisos_pendientes(), public.radar_avisos_registrar(jsonb, bigint),
  public.radar_envios_pendientes(boolean), public.radar_envio_registrar(uuid, bigint[], boolean, text)
TO service_role;

-- Los eventos anteriores a esta migración no generan avisos.
INSERT INTO homes.radar_cursor (nombre, valor)
SELECT 'avisos', COALESCE(max(id), 0) FROM homes.radar_evento
ON CONFLICT (nombre) DO NOTHING;
