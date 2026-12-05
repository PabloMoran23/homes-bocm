-- Radar: ficha integrada (fecha del hito + cifras válidas + ubicación genérica + etapa por trámite).
--
-- Sustituye a las migraciones sueltas de las ramas fecha-hito (20261209010000_radar_fecha_hito.sql)
-- y radar-cifras (20261209030000_radar_cifras_validas.sql), que partían de main y, aplicadas,
-- habrían revertido la ubicación exacta por evidencia (PR #1219, ya aplicada en prod).
--
-- BASE: definiciones VIGENTES EN PROD el 2026-12-05 (pg_get_functiondef):
--   homes.radar_plan_calcular  md5 104602c833bf93655716747e7b5fc1f1 (incluye radar_ubicacion_precisa)
--   homes.radar_detalle        md5 bf9b76a6deeafbd1152321ad1d3d03b8
-- Requiere aplicadas antes (rama fix/ubicacion-exacta-evidencia, PR #1219), en este orden:
--   20261209010000_radar_ubicacion_exacta.sql (ya en prod)
--   20261209021000_radar_cola_ubicacion.sql
--   20261209031000_radar_punto_generico.sql (crea y llena homes.radar_punto_generico; no encola)
-- No ejecutar homes.radar_punto_generico_encolar(): lo cubre el recálculo.
-- Aplicar esta migración y lanzar el recálculo seguidos: lo que encole una carga real entre medias lo
-- recalcula el cron con las reglas nuevas frente a su radar_estado antiguo, y sus avisos mezclarían el
-- cambio real con el de reglas.
--
-- Cambios sobre esa base, y solo estos:
--   1. Fecha del hito = fecha del HECHO, no la del documento que lo cita (fuente_fecha):
--      homes.radar_fecha_hecho / radar_fecha_dmy; CTE hito_valido e hitos; LATERAL «hito»
--      (desempate determinista, sin noticias de contexto, previsiones ni plan general padre;
--      fecha del portal municipal solo como respaldo y rotulada como tal).
--      Informe: auditoria-radar-2026-12-05/sesiones/fecha-hito.md
--   2. Cifras válidas (rama radar-cifras 5e7b0b85, db/radar_cifras_validas.sql): homes.radar_cifra_motivo /
--      radar_cifra_m2 / radar_plan_cifras; la CTE
--      «cifras» llama a radar_plan_cifras. Informe: sesiones/cifras.md
--   4. Ubicación: no es exacta si el punto está en homes.radar_punto_generico (centroide de portal
--      compartido por 15 o más ámbitos). El resto de la ubicación es la de prod.
--   3. radar_detalle: cada dato de la investigación lleva fechaHecho (la web ordena la cronología por ella).
--   5. Etapa = la del último trámite por fecha del hecho (radar_tramite_de, radar_tramite_etapa,
--      radar_etapa_tramite, radar_tramite_prioridad, radar_plan_etapa; sesión de etapa, rama etapa-sql
--      04540ce0; mismas filas candidatas y exclusiones que el hito). Sustituye al CASE sobre el rótulo del hito; respaldo: fase_normalizada. Informe: sesiones/etapa.md
--
-- Después: un único recálculo por lotes con db/radar_ficha_backfill.py (no regenera avisos).
--
-- Coste: radar_plan_calcular pasa de ~0,9 a ~2,4 ms por ficha (local), por radar_fecha_hecho y
-- radar_tramite_de por dato (se calculan una sola vez y los comparten hito y etapa).
-- radar_refrescar_todo() recalcula toda la base: necesita un statement_timeout amplio (o usar
-- el backfill por lotes).
-- Pendiente para una migración posterior: la cola (radar_cola_encolar) no vigila
-- proyecto.raw_features_json (fecha del portal), sector_geo_key ni sector_key.

-- Por si alguna base de pruebas tiene la versión de 2 argumentos (nunca aplicada en prod).
DROP FUNCTION IF EXISTS homes.radar_fecha_hecho(text, date);

-- Fecha del hecho narrado en un dato de investigación.
--  p_valor: texto del dato; p_fuente: fuente_fecha (fecha del DOCUMENTO); p_etiqueta: rótulo del dato;
--  p_fuente_txt: nombre y URL de la fuente (para saber si es un boletín o un anuncio).
--  * Se normaliza el apóstrofo tipográfico (8 d’octubre).
--  * Fechas de normas citadas («Ley 9/2001, de 17 de julio», «Real Decreto…», «Llei», «Decret legislatiu») no son el hecho, salvo
--    que el rótulo trate de la propia norma (p. ej. «Declaración de interés general»), no narre un
--    trámite y no haya otra fecha.
--  * Si el texto cita la propia fuente (±1 día) -> fuente_fecha.
--  * Si cita fechas completas (o «Decreto 1639/2020, de 7 de julio») -> la más reciente que no sea
--    posterior a la fuente. Se queda la fuente solo si es una publicación del acuerdo (boletín,
--    anuncio o tablón, o el texto narra una publicación efectiva, no «pendiente de publicación») y como
--    mucho 120 días posterior; si no, la del texto.
--  * Solo mes y año: la fuente si es de ese mes o del siguiente; si no, igual que arriba con el día 1.
--  * Solo años (sin contar números de expediente o norma: 2023/836, IA/38/2005, Ley 9/2001, exp. núm. 2019), todos
--    anteriores al de la fuente -> NULL (cita retrospectiva, no es hito).
--  * Sin fecha en el texto -> fuente_fecha.
--  STABLE: usa current_date.
CREATE OR REPLACE FUNCTION homes.radar_fecha_hecho(p_valor text, p_fuente date, p_etiqueta text DEFAULT NULL, p_fuente_txt text DEFAULT NULL)
RETURNS date
LANGUAGE plpgsql
STABLE
SET search_path = pg_catalog
AS $$
DECLARE
  meses constant text := 'enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre|gener|febrer|març|marc|maig|juny|juliol|agost|setembre|novembre|desembre|xaneiro|febreiro|maio|xuño|xullo|setembro|outubro|novembro|decembro';
  norma constant text := '(?:ley(?: org[aá]nica| foral)?|llei(?: org[aà]nica)?|real decreto(?:-ley| legislativo)?|decreto(?:-ley| legislativo)|decret(?:-llei| legislatiu)|r\.? ?d\.?)\s+\d+/(\d{4}),?(?: (?:de|del) (\d{1,2}) d[e''] ?(' || 'enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre|gener|febrer|març|marc|maig|juny|juliol|agost|setembre|novembre|desembre|xaneiro|febreiro|maio|xuño|xullo|setembro|outubro|novembro|decembro' || '))?';
  t text := lower(translate(coalesce(p_valor, ''), '’‘´`', ''''''''''));
  resto text;
  lim date := least(current_date, coalesce(p_fuente + 7, current_date));
  m text[];
  f date;
  mejor date;
  mejor_mes date;
  mejor_norma date;
  max_anio int;
  coincide boolean := false;
  publicacion boolean;
  con_mes boolean;
BEGIN
  -- Comprobaciones baratas antes de cada búsqueda (radar_plan_calcular llama a esto por dato).
  IF t !~ '\d' THEN
    RETURN p_fuente;  -- sin ningún número no hay fecha ni año que valga
  END IF;
  -- Normas citadas: se apartan del texto y se guardan como último recurso.
  IF t ~ '\m(ley|llei|decret|r\.? ?d)' AND t ~ norma THEN
    FOR m IN SELECT regexp_matches(t, norma, 'g') LOOP
      f := CASE WHEN m[2] IS NOT NULL THEN homes.radar_fecha_dmy(m[2], m[3], m[1]) END;  -- solo citas con día y mes
      IF f IS NOT NULL AND f <= lim THEN mejor_norma := greatest(mejor_norma, f); END IF;
    END LOOP;
    t := regexp_replace(t, norma, ' ', 'g');
  END IF;
  con_mes := t ~ meses;
  -- 12 de marzo de 2026 / 12 d'abril del 2026
  -- (cada FOR … IN SELECT es una consulta interna: solo se entra si el patrón aparece)
  IF con_mes AND t ~ ('(\d{1,2})(?:º|\.º)? d[e''] ?(?:l )?(' || meses || ') (?:de|del|d'') ?(\d{4})') THEN
  FOR m IN SELECT regexp_matches(t, '(\d{1,2})(?:º|\.º)? d[e''] ?(?:l )?(' || meses || ') (?:de|del|d'') ?(\d{4})', 'g') LOOP
    f := homes.radar_fecha_dmy(m[1], m[2], m[3]);
    IF f IS NOT NULL AND f <= lim THEN mejor := greatest(mejor, f); coincide := coincide OR abs(f - p_fuente) <= 1; END IF;
  END LOOP;
  END IF;
  -- Decreto 1639/2020, de 7 de julio (decreto o resolución del propio expediente)
  IF con_mes AND t ~ '/\d{4},? de \d{1,2} de ' THEN
  FOR m IN SELECT regexp_matches(t, '/(\d{4}),? de (\d{1,2}) de (' || meses || ')\M', 'g') LOOP
    f := homes.radar_fecha_dmy(m[2], m[3], m[1]);
    IF f IS NOT NULL AND f <= lim THEN mejor := greatest(mejor, f); coincide := coincide OR abs(f - p_fuente) <= 1; END IF;
  END LOOP;
  END IF;
  -- 12/03/2026, 12-03-2026, 12.03.2026
  IF t ~ '\d[/.-]\d{1,2}[/.-]\d{4}' THEN
  FOR m IN SELECT regexp_matches(t, '\m(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\M', 'g') LOOP
    BEGIN f := make_date(m[3]::int, m[2]::int, m[1]::int); EXCEPTION WHEN others THEN f := NULL; END;
    IF f IS NOT NULL AND f <= lim THEN mejor := greatest(mejor, f); coincide := coincide OR abs(f - p_fuente) <= 1; END IF;
  END LOOP;
  END IF;
  -- «el 3 de septiembre» sin año: año de la fuente (o el anterior si quedaría en el futuro)
  IF p_fuente IS NOT NULL AND con_mes THEN
    resto := regexp_replace(regexp_replace(t, '(\d{1,2})(?:º|\.º)? d[e''] ?(?:l )?(' || meses || ') (?:de|del|d'') ?(\d{4})', ' ', 'g'),
                            '/(\d{4}),? de (\d{1,2}) de (' || meses || ')\M', ' ', 'g');
    IF resto ~ ('\m(\d{1,2}) d[e''] ?(' || meses || ')\M') THEN
    FOR m IN SELECT regexp_matches(resto, '\m(\d{1,2}) d[e''] ?(' || meses || ')\M', 'g') LOOP
      f := homes.radar_fecha_dmy(m[1], m[2], extract(year FROM p_fuente)::text);
      IF f > p_fuente + 7 THEN f := homes.radar_fecha_dmy(m[1], m[2], (extract(year FROM p_fuente)::int - 1)::text); END IF;
      IF f IS NOT NULL AND f <= lim THEN mejor := greatest(mejor, f); coincide := coincide OR abs(f - p_fuente) <= 1; END IF;
    END LOOP;
    END IF;
  END IF;
  -- Fecha de la norma: solo si el dato trata de la propia norma (el rótulo la nombra o es una
  -- declaración de interés general), no narra un trámite y no hay ninguna otra fecha.
  IF mejor IS NULL AND mejor_norma IS NOT NULL
     AND coalesce(p_etiqueta, '') ~* '\mley\M|decreto|declaraci[oó]n de inter[eé]s|norma'
     AND coalesce(p_etiqueta, '') !~* 'aprob|aprov|public|informaci|licenc|adjudic|inicio|recepci|reparcel|exposici|entrada en vigor|alegaci|sometid|tramit' THEN
    mejor := mejor_norma;
  END IF;
  -- ¿La fuente es la publicación del acuerdo? Boletín, anuncio o tablón (no cualquier sede), o el
  -- texto narra una publicación efectiva (no «pendiente de publicación»).
  publicacion := (coalesce(p_fuente_txt, '') ~* 'bolet[ií]n|butllet|diari[oa]? oficial|\m(boe|bocm|bocyl|boja|borm|bopa|bopb|bop|boc|bon|bor|boa|bog|dogv?|dogc|docm|doe|bib)\M|bocm\.es|boe\.es|/bop|tabl[oó]n|edict|anunci'
                  OR t ~* 'publicad[oa]s?\M|se public[oó]|fue publicad|public[oó] (el|la|en)|publicaci[oó]n (del? .{0,40})?(en|el) (el )?(bolet|diari|butllet|bo[a-z]{1,4}\M|tabl)|anuncio (publicado|en el)|edicto|tabl[oó]n|\m(boe|bocm|bocyl|boja|borm|bopa|bop|dogv?|dogc)\M')
              AND t !~* 'pendiente de (su )?publicaci|sin publicar|no (se )?ha (sido )?publicad|a falta de (su )?publicaci';
  IF mejor IS NOT NULL THEN
    IF p_fuente IS NULL THEN RETURN mejor; END IF;
    IF coincide OR p_fuente <= mejor OR (publicacion AND p_fuente - mejor <= 120) THEN RETURN p_fuente; END IF;
    RETURN mejor;
  END IF;
  -- en abril de 2016
  IF con_mes AND t ~ ('\m(?:en|de|desde|hasta) (' || meses || ') (?:de|del) (\d{4})') THEN
    FOR m IN SELECT regexp_matches(t, '\m(?:en|de|desde|hasta) (' || meses || ') (?:de|del) (\d{4})', 'g') LOOP
      f := homes.radar_fecha_dmy('1', m[1], m[2]);
      IF f IS NOT NULL AND f <= lim THEN mejor_mes := greatest(mejor_mes, f); END IF;
    END LOOP;
  END IF;
  IF mejor_mes IS NOT NULL THEN
    IF p_fuente IS NULL THEN RETURN mejor_mes; END IF;
    -- «en abril de 2026» con fuente de abril o mayo: la fuente (no inventar el día 1).
    IF p_fuente < (mejor_mes + interval '2 months')::date OR (publicacion AND p_fuente - mejor_mes <= 120) THEN RETURN p_fuente; END IF;
    RETURN mejor_mes;
  END IF;
  IF p_fuente IS NULL THEN RETURN NULL; END IF;
  -- Solo años: sin números de expediente o norma (con barra, o tras exp./n.º).
  resto := regexp_replace(regexp_replace(t, '\S*\d+/\d+\S*', ' ', 'g'), '\m(?:(?:exp(?:ediente|te)?\.?|n[uú]m(?:ero)?\.?|n\.?\s?º)\s*)+\S+', ' ', 'g');
  IF resto ~ '\m(19[5-9]\d|20[0-3]\d)\M' THEN
    SELECT max(y[1]::int) INTO max_anio FROM regexp_matches(resto, '\m(19[5-9]\d|20[0-3]\d)\M', 'g') y
     WHERE y[1]::int <= extract(year FROM lim);
  END IF;
  IF max_anio IS NOT NULL AND max_anio < extract(year FROM p_fuente) THEN RETURN NULL; END IF;
  RETURN p_fuente;
END;
$$;

CREATE OR REPLACE FUNCTION homes.radar_fecha_dmy(p_d text, p_mes text, p_y text)
RETURNS date
LANGUAGE plpgsql
IMMUTABLE
SET search_path = pg_catalog
AS $$
DECLARE n int;
BEGIN
  n := CASE lower(p_mes)
    WHEN 'enero' THEN 1 WHEN 'gener' THEN 1 WHEN 'xaneiro' THEN 1
    WHEN 'febrero' THEN 2 WHEN 'febrer' THEN 2 WHEN 'febreiro' THEN 2
    WHEN 'marzo' THEN 3 WHEN 'març' THEN 3 WHEN 'marc' THEN 3
    WHEN 'abril' THEN 4
    WHEN 'mayo' THEN 5 WHEN 'maig' THEN 5 WHEN 'maio' THEN 5
    WHEN 'junio' THEN 6 WHEN 'juny' THEN 6 WHEN 'xuño' THEN 6
    WHEN 'julio' THEN 7 WHEN 'juliol' THEN 7 WHEN 'xullo' THEN 7
    WHEN 'agosto' THEN 8 WHEN 'agost' THEN 8
    WHEN 'septiembre' THEN 9 WHEN 'setiembre' THEN 9 WHEN 'setembre' THEN 9 WHEN 'setembro' THEN 9
    WHEN 'octubre' THEN 10 WHEN 'outubro' THEN 10
    WHEN 'noviembre' THEN 11 WHEN 'novembre' THEN 11 WHEN 'novembro' THEN 11
    WHEN 'diciembre' THEN 12 WHEN 'desembre' THEN 12 WHEN 'decembro' THEN 12
  END;
  RETURN make_date(p_y::int, n, p_d::int);
EXCEPTION WHEN others THEN RETURN NULL;
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_fecha_hecho(text, date, text, text) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION homes.radar_fecha_dmy(text, text, text) FROM PUBLIC, anon, authenticated;

-- 1. Validación de un dato -----------------------------------------------------
CREATE OR REPLACE FUNCTION homes.radar_cifra_motivo(
  p_campo text, p_clave text, p_valor_numero double precision, p_unidad text,
  p_etiqueta text, p_valor text)
RETURNS text
LANGUAGE sql
IMMUTABLE PARALLEL SAFE
SET search_path = pg_catalog
AS $f$
WITH x AS (
  SELECT lower(COALESCE(p_etiqueta, '')) AS et,
         lower(COALESCE(p_etiqueta, '') || ' | ' || COALESCE(p_valor, '')) AS ev,
         lower(COALESCE(p_valor, '')) AS va,
         replace(lower(btrim(COALESCE(p_unidad, ''))), '²', '2') AS un
)
SELECT CASE
  WHEN p_valor_numero IS NULL OR p_valor_numero <= 0 THEN 'sin cifra'
  -- superficie de suelo
  WHEN p_campo = 'superficie' AND x.un NOT IN ('m2', 'm2s', 'm2t', 'ha', 'hectareas', 'hectáreas', 'km2')
    THEN 'unidad no es superficie'
  WHEN p_campo = 'superficie' AND x.et ~ '€|\meuros?\M|\meur\M|presupuest|importe|inversi[oó]n|\mcoste|valor estimado'
    THEN 'importe en euros'
  WHEN p_campo = 'superficie' AND x.et ~ 'edificab|techo|construid|edificad|sostre|constru[iï]t|edificat'
    THEN 'es techo o construida, no suelo'
  WHEN p_campo = 'superficie' AND x.et ~ 'existent|catastr|cadastr'
    THEN 'existente o catastral'
  WHEN p_campo = 'superficie'
    AND (p_valor_numero * CASE WHEN x.un IN ('ha', 'hectareas', 'hectáreas') THEN 1e4 WHEN x.un = 'km2' THEN 1e6 ELSE 1 END
         NOT BETWEEN 50 AND 50e6)
    THEN 'fuera de rango'
  -- edificabilidad (m² de techo)
  WHEN p_campo = 'edificabilidad' AND p_valor_numero < 20
    THEN 'coeficiente, no m²'
  WHEN p_campo = 'edificabilidad' AND x.ev ~ '€|\meuros?\M|presupuest|importe'
    THEN 'importe en euros'
  WHEN p_campo = 'edificabilidad' AND x.et ~ 'existent|catastr|cadastr'
    THEN 'existente o catastral'
  -- parte de la cifra
  -- (en superficie, «ampliación/adicional» suele ser el propio ámbito del expediente: no se excluye)
  WHEN p_campo IN ('superficie', 'edificabilidad')
    AND x.et ~ 'cesi[oó]n|cessi[oó]|\m10 ?%|transfer|trasvase|increment|augment|reducci[oó]|exceso|excés|compensaci[oó]'
    THEN 'parte (cesión, ampliación, transferencia)'
  WHEN p_campo = 'edificabilidad' AND x.et ~ 'adicional|ampliaci[oó]'
    THEN 'parte (cesión, ampliación, transferencia)'
  WHEN p_campo = 'viviendas' AND x.et ~ 'increment|augment|adicional|ampliaci[oó]'
    THEN 'parte (incremento)'
  -- salvedades que escribe la investigación
  WHEN x.ev ~ ('no (es|son|corresponde|equivale)[^.;]{0,70}(expediente|modificaci|parcela|exclusiv|espec[ií]fic|atribu|propia)'
             || '|no atribuible|no es espec[ií]fica|sector completo|del conjunto del (sector|plan|pol[ií]gono|[aá]rea)'
             || '|todo el sector|no es una medici[oó]n')
    THEN 'otro ámbito (lo dice el dato)'
  WHEN x.et ~ '\moriginal\M' OR x.ev ~ ('anulad|anul·l|derogad|hist[oòó]ric|ordenaci[oó]n (anterior|previa|original)|planeamiento anterior'
             || '|plan parcial (de (19|20)[0-9][0-9]|original)|preexistent|remanente|no es una cifra nueva'
             || '|no acredita (la )?edificabilidad vigente|antes del|situaci[oó]n anterior|no (es la )?cifra actual')
    THEN 'cifra histórica o anulada'
END
FROM x
$f$;
REVOKE ALL ON FUNCTION homes.radar_cifra_motivo(text, text, double precision, text, text, text) FROM PUBLIC, anon, authenticated;

-- Superficie en m² a partir de valor y unidad (ha y km² se convierten).
CREATE OR REPLACE FUNCTION homes.radar_cifra_m2(p_valor_numero double precision, p_unidad text)
RETURNS double precision
LANGUAGE sql
IMMUTABLE PARALLEL SAFE
SET search_path = pg_catalog
AS $f$
SELECT p_valor_numero * CASE replace(lower(btrim(COALESCE(p_unidad, ''))), '²', '2')
  WHEN 'ha' THEN 1e4 WHEN 'hectareas' THEN 1e4 WHEN 'hectáreas' THEN 1e4 WHEN 'km2' THEN 1e6 ELSE 1 END
$f$;
REVOKE ALL ON FUNCTION homes.radar_cifra_m2(double precision, text) FROM PUBLIC, anon, authenticated;

-- 2. Selección de cifras por investigación --------------------------------------
CREATE OR REPLACE FUNCTION homes.radar_plan_cifras(p_inv_ids bigint[])
RETURNS TABLE (
  investigacion_id bigint,
  viviendas double precision,
  viviendas_texto text,
  superficie_m2 double precision,
  edificabilidad_m2 double precision,
  promotor text,
  promotor_rol text,
  constructor text,
  programa text,
  datos bigint,
  cifras_revision text[])
LANGUAGE sql
STABLE
SET search_path = homes, pg_catalog
AS $f$
WITH dato AS (
  SELECT d.*,
    ((d.confianza = 'alta')::int * 2 + COALESCE(d.destacado, false)::int + (d.fuente_tipo = 'oficial')::int) AS peso
  FROM homes.proyecto_dato_extra d
  WHERE d.publicable AND d.investigacion_id = ANY (p_inv_ids)
),
cand AS (
  -- Candidatas de cada campo, con su motivo de rechazo (NULL = vale).
  SELECT d.investigacion_id, d.peso, d.fuente_fecha, d.orden, d.valor,
    c.campo,
    CASE WHEN c.campo = 'superficie' THEN homes.radar_cifra_m2(d.valor_numero, d.unidad) ELSE d.valor_numero END AS v,
    homes.radar_cifra_motivo(c.campo, d.clave, d.valor_numero, d.unidad, d.etiqueta, d.valor) AS motivo
  FROM dato d
  CROSS JOIN LATERAL (VALUES
    ('viviendas', d.clave = 'num_viviendas' AND d.valor_numero > 0 AND d.valor_numero < 100000
       AND COALESCE(d.unidad, 'viviendas') IN ('viviendas', '')
       AND d.etiqueta ~* 'vivien|habitatg|residencial|alojamient|unidades'
       AND d.valor !~* 'aves|cabezas|plazas|animales|existentes|actuales|censad'),
    ('superficie', d.clave = 'sup_total_m2' AND d.valor_numero > 0),
    ('edificabilidad', (d.clave IN ('sup_edificable_m2', 'edificabilidad_total_m2', 'edificabilidad_maxima_m2t')
       OR (d.unidad = 'm2' AND d.etiqueta ~* 'edificab')) AND d.valor_numero > 0)
  ) AS c(campo, aplica)
  WHERE c.aplica
),
elegida AS (
  SELECT k.investigacion_id,
    (array_agg(k.v ORDER BY k.peso DESC, k.fuente_fecha DESC NULLS LAST, k.orden) FILTER (WHERE k.campo = 'viviendas' AND k.motivo IS NULL))[1] AS viviendas,
    (array_agg(left(k.valor, 220) ORDER BY k.peso DESC, k.fuente_fecha DESC NULLS LAST, k.orden) FILTER (WHERE k.campo = 'viviendas' AND k.motivo IS NULL))[1] AS viviendas_texto,
    (array_agg(k.v ORDER BY k.peso DESC, k.fuente_fecha DESC NULLS LAST, k.orden) FILTER (WHERE k.campo = 'superficie' AND k.motivo IS NULL))[1] AS superficie_m2,
    (array_agg(k.v ORDER BY k.peso DESC, k.fuente_fecha DESC NULLS LAST, k.orden) FILTER (WHERE k.campo = 'edificabilidad' AND k.motivo IS NULL))[1] AS edificabilidad_m2,
    array_agg(DISTINCT k.campo || ': ' || k.motivo) FILTER (WHERE k.motivo IS NOT NULL) AS rechazos
  FROM cand k
  GROUP BY k.investigacion_id
),
resto AS (
  SELECT d.investigacion_id,
    (array_agg(left(d.valor, 240) ORDER BY d.peso DESC, d.orden) FILTER (WHERE d.clave = 'promotor' AND d.valor !~* 'sin (entidad|identificar)|no (consta|identificad)'))[1] AS promotor,
    (array_agg(left(d.etiqueta, 90) ORDER BY d.peso DESC, d.orden) FILTER (WHERE d.clave = 'promotor' AND d.valor !~* 'sin (entidad|identificar)|no (consta|identificad)'))[1] AS promotor_rol,
    (array_agg(left(d.valor, 240) ORDER BY d.peso DESC, d.orden) FILTER (WHERE d.clave = 'constructor'))[1] AS constructor,
    left(string_agg(d.valor, ' ' ORDER BY d.orden) FILTER (WHERE d.bloque = 'programa'), 1500) AS programa,
    count(*) AS datos
  FROM dato d
  GROUP BY d.investigacion_id
),
coherencia AS (
  SELECT e.*,
    (e.edificabilidad_m2 > 4 * e.superficie_m2) IS TRUE AS techo_incoherente,
    (e.viviendas / (e.superficie_m2 / 1e4) > 300) IS TRUE AS densidad_incoherente
  FROM elegida e
)
SELECT r.investigacion_id,
  CASE WHEN c.densidad_incoherente THEN NULL ELSE c.viviendas END,
  CASE WHEN c.densidad_incoherente THEN NULL ELSE c.viviendas_texto END,
  CASE WHEN c.techo_incoherente OR c.densidad_incoherente THEN NULL ELSE c.superficie_m2 END,
  CASE WHEN c.techo_incoherente THEN NULL ELSE c.edificabilidad_m2 END,
  r.promotor, r.promotor_rol, r.constructor, r.programa, r.datos,
  NULLIF(COALESCE(c.rechazos, '{}')
    || CASE WHEN c.techo_incoherente THEN ARRAY['coherencia: edificabilidad > 4 × superficie'] ELSE '{}' END
    || CASE WHEN c.densidad_incoherente THEN ARRAY['coherencia: más de 300 viviendas/ha'] ELSE '{}' END, '{}')
FROM resto r
LEFT JOIN coherencia c ON c.investigacion_id = r.investigacion_id
$f$;
REVOKE ALL ON FUNCTION homes.radar_plan_cifras(bigint[]) FROM PUBLIC, anon, authenticated;

-- Trámite de un texto (rótulo + valor). IMMUTABLE: patrones fijos.
CREATE OR REPLACE FUNCTION homes.radar_tramite_de(p_rotulo text, p_valor text)
RETURNS text
LANGUAGE plpgsql
IMMUTABLE
PARALLEL SAFE
SET search_path = pg_catalog
AS $$
DECLARE
  -- Orden = prioridad: si un texto encaja en varios, gana el primero que no esté negado.
  codigos constant text[] := ARRAY['anulacion', 'licencia_obra', 'obras_urb', 'proy_urb', 'gestion',
    'ap_definitiva', 'ap_provisional', 'ap_inicial', 'ambiental', 'inicio'];
  patrones constant text[] := ARRAY[
    'anula(cion|da|do)|\yanulo\y|sentencia .*anul|deja(r)? sin efecto|caducidad|archivo del expediente|desistimiento',
    'licencia (de|municipal de) obras?|licencia urbanistica|obra mayor|primera ocupacion|inicio de (las )?obras de edificacion|edificacion ejecutada|construccion de (las )?viviendas|viviendas entregadas|llave',
    'obras de urbanizacion|recepcion de (las )?obras|recepcion de la urbanizacion|urbanizacion ejecutada|ejecucion de las obras|reurbanizacion|obras de (mejora urbana|regeneracion|reurbanizacion)|fase de (las )?obras',
    'proyectos? de urbanizacion|projectes? d.urbanitzacio',
    -- «compensación» solo como sistema de gestión, no «convenio de cesiones y compensaciones».
    'reparcel|(junta|proyecto|sistema) de compensacion|equidistribucion|estatutos y bases|programa de actuacion|\ypai\y|agente urbanizador|normalizacion de fincas|sustitucion del sistema|incumplimiento de (los )?deberes|expropiaci|expropiatori|justiprecio|tasacion conjunta|operacion juridica complementaria|delimitacion de (la )?unidad',
    'aprobacion definitiva|aprobad[oa]s? definitivamente|aprobo definitivamente|aprovacio definitiva|aprovat definitivament|entrada en vigor|publicacion (de la|de las) normas?|publicacion de la normativa|texto refundido',
    'aprobacion provisional|aprobad[oa]s? provisionalmente|aprobo provisionalmente|aprovacio provisional|aprovat provisionalment',
    'aprobacion inicial|aprobad[oa]s? inicialmente|aprobo inicialmente|aprovacio inicial|aprovat inicialment|informacion publica|informacio publica|exposicion publica|alegacion|\yavance\y|consulta publica|admision a tramite|participacion publica',
    'evaluacion ambiental|informe ambiental|declaracion ambiental|documento de alcance|impacto ambiental|\yiate\y',
    'inicio del procedimiento|incoacion|formulacion|encargo de redaccion|redaccion del'];
  -- Negación DELANTE del trámite (hasta 40 caracteres antes), para todos los trámites. \y: palabra
  -- entera («pendiente» no debe encontrarse dentro de «independientes»).
  neg_antes constant text := '\y(no acredita|no consta|sin que conste|no se ha|no ha sido|no han sido|todavia no|aun no|pendiente|propuesta|propone|solicit|rescind|rescision|desestim)';
  -- Además, solo para la aprobación definitiva (lo que no la alcanza sigue en tramitación).
  neg_antes_ad constant text := '\y(continuacion|continuar|hacia la|antes de|para (su |la )?|a efectos de|previ[ao] a|en fase de|remision|sin efecto|anulad|suspendid|caducad|desistimiento|archivo|ni la)';
  -- Negación DETRÁS (justo después del trámite): «aprobación definitiva no acreditada / pendiente».
  neg_despues constant text := '\y(no (esta |estan |ha sido |han sido |fue |queda )?acreditad|no consta|pendiente|sin (aprobar|ejecutar|acreditar|resolver)|en tramite|solicitad)';
  -- Un recurso (aunque pida la anulación) no es una anulación.
  neg_anulacion constant text := '\y(recurso|desestim|solicit|pretension)';
  -- Fiscal, presupuestario y dominio público (concesiones, pliegos): no son trámites urbanísticos (Granada, Ronda).
  fiscal constant text := 'concesion (administrativa|demanial)|uso privativo|\ypliegos?\y|ordenanza fiscal|\ytasas?\y|precio publico|(suplementos?|modificacion(es)?|creditos? extraordinarios?) de credito|presupuest';
  -- Rendimiento: sin SELECT internos, pocas expresiones distintas por llamada (la caché de regex de
  -- PostgreSQL guarda 32) y sin llamar a radar_plano. Un filtro previo con la unión de patrones era MÁS lento.
  -- = homes.radar_plano(), en línea (una llamada menos por texto).
  r text := translate(lower(COALESCE(p_rotulo, '')), 'áéíóúàèìòùäëïöüâêîôûñç·', 'aeiouaeiouaeiouaeiounc.');
  v text := translate(lower(COALESCE(p_valor, '')), 'áéíóúàèìòùäëïöüâêîôûñç·', 'aeiouaeiouaeiouaeiounc.');
  t text;
  i int;
  negado boolean;
  hay_neg boolean;
  hay_neg_ad boolean;
BEGIN
  IF concat_ws(' ', CASE WHEN p_rotulo IS NOT NULL THEN r END, CASE WHEN p_valor IS NOT NULL THEN v END) ~ fiscal THEN
    RETURN NULL;
  END IF;
  -- Revocar un acuerdo concreto (p. ej. la aprobación inicial de un proyecto) es un paso atrás,
  -- no una etapa: la fila no cuenta y manda el trámite anterior (Dueñas).
  IF r ~ 'revoca' OR left(v, 120) ~ '\yrevoc' THEN RETURN NULL; END IF;
  FOREACH t IN ARRAY ARRAY[r, left(v, 400)] LOOP
    CONTINUE WHEN t = '';
    -- Comprobación barata, una vez por texto: las expresiones de negación solo se evalúan si
    -- aparece alguna de sus palabras (la mayoría de filas no tiene ninguna).
    hay_neg := t ~ '\y(no|pendiente|propuesta|propone|solicit|rescind|rescision|desestim|sin|todavia|aun|recurso|pretension)';
    hay_neg_ad := t ~ '(continua|hacia|antes de|para|a efectos|previ|en fase|remision|sin efecto|anulad|suspendid|caducad|desist|archivo|ni la)';
    FOR i IN 1 .. 10 LOOP
      CONTINUE WHEN t !~ patrones[i];
      -- Negado delante (hasta 40 caracteres) o justo detrás del trámite.
      negado := hay_neg AND t ~ (neg_antes || '.{0,40}(?:' || patrones[i] || ')|(?:' || patrones[i] || ')[ ,]{0,2}' || neg_despues)
        OR (hay_neg AND i = 1 AND t ~ (neg_anulacion || '.{0,40}(?:' || patrones[1] || ')'));
      IF i = 6 AND (negado OR hay_neg_ad AND t ~ (neg_antes_ad || '.{0,40}(?:' || patrones[6] || ')')) THEN
        RETURN 'ap_en_curso';
      END IF;
      -- Negado: este trámite no está acreditado; se prueba el siguiente.
      CONTINUE WHEN negado;
      RETURN codigos[i];
    END LOOP;
  END LOOP;
  RETURN NULL;
END;
$$;

-- Etapa de un trámite, según el instrumento (título de la ficha).
CREATE OR REPLACE FUNCTION homes.radar_tramite_etapa(p_tramite text, p_instrumento text)
RETURNS text
LANGUAGE sql
IMMUTABLE
PARALLEL SAFE
SET search_path = pg_catalog
AS $$
  SELECT CASE
    -- Instrumentos que no son urbanísticos: ordenanzas fiscales o reguladoras, prestaciones
    -- patrimoniales, actividades (calificación ambiental, licencia de actividad), concesiones y
    -- presupuestos. Sin etapa por trámite (Lepe, El Ejido, Carmona).
    WHEN i ~ 'ordenanza (fiscal|reguladora)|prestacion patrimonial|calificacion ambiental|licencia (de |municipal de )?(actividad|apertura)|actividad clasificada|suplementos? de credito|presupuest|concesion (administrativa|demanial)|uso privativo'
      THEN NULL
    -- Una ficha que ES un proyecto de urbanización no queda por debajo de Urbanización (El Ejido).
    WHEN e IN ('Aprobado', 'En tramitación', 'Gestión') AND i ~ '^\s*(proyecto de urbanizacion|projecte d.urbanitzacio)'
      THEN 'Urbanización'
    -- Solo si la ficha ES el instrumento de gestión (el título empieza por él): aprobar o tramitar
    -- un proyecto de reparcelación o de normalización es Gestión (Boecillo). Un título que solo
    -- menciona el PAI o una compensación no fuerza la etapa.
    WHEN e IN ('Aprobado', 'En tramitación') AND i ~ ('^\W*((aprobacion (inicial|provisional|definitiva)|modificacion|modificado( n\W*\d+| \d+)?|texto refundido|adenda) (puntual )?(del?|al) (la |los )?)?'
      || '(proyectos? de (reparcelacion|normalizacion|compensacion|expropiacion|equidistribucion|actuacion .{0,40}reparcel)|projecte de reparcel|reparcel|normalizacion de fincas'
      || '|(disolucion de la )?junta de compensacion|estatutos (y bases )?(de la junta de compensacion)?|programa de actuacion integrada|\ypai\y|expropiaci'
      || '|operacion juridica complementaria|sustitucion del sistema|(re)?delimitacion de (la )?unidad)')
      THEN 'Gestión'
    ELSE e
  END
  FROM (SELECT
    CASE p_tramite
      WHEN 'anulacion' THEN 'Otros trámites'
      WHEN 'licencia_obra' THEN 'Edificación'
      WHEN 'obras_urb' THEN 'Urbanización'
      WHEN 'proy_urb' THEN 'Urbanización'
      WHEN 'gestion' THEN 'Gestión'
      WHEN 'ap_definitiva' THEN 'Aprobado'
      WHEN 'ap_provisional' THEN 'En tramitación'
      WHEN 'ap_en_curso' THEN 'En tramitación'
      WHEN 'ap_inicial' THEN 'En tramitación'
      WHEN 'ambiental' THEN 'En tramitación'
      WHEN 'inicio' THEN 'En tramitación'
    END AS e,
    translate(lower(COALESCE(p_instrumento, '')), 'áéíóúàèìòùäëïöüâêîôûñç·', 'aeiouaeiouaeiouaeiounc.') AS i) x;
$$;

-- Lo que se pidió: etapa de UNA fila (rótulo, valor) para una ficha con ese instrumento.
CREATE OR REPLACE FUNCTION homes.radar_etapa_tramite(p_rotulo text, p_valor text, p_instrumento text)
RETURNS text
LANGUAGE sql
IMMUTABLE
PARALLEL SAFE
SET search_path = pg_catalog
AS $$ SELECT homes.radar_tramite_etapa(homes.radar_tramite_de(p_rotulo, p_valor), p_instrumento); $$;

-- Prioridad para desempatar a igual fecha (menor = más avanzado).
CREATE OR REPLACE FUNCTION homes.radar_tramite_prioridad(p_tramite text)
RETURNS integer
LANGUAGE sql
IMMUTABLE
PARALLEL SAFE
AS $$ SELECT COALESCE(array_position(ARRAY['anulacion', 'licencia_obra', 'obras_urb', 'proy_urb', 'gestion',
  'ap_definitiva', 'ap_provisional', 'ap_inicial', 'ambiental', 'inicio', 'ap_en_curso'], p_tramite), 99); $$;

-- Etapa por proyecto: último trámite clasificado por fecha del hecho.
CREATE OR REPLACE FUNCTION homes.radar_plan_etapa(p_ids text[])
RETURNS TABLE (proyecto_id text, etapa text, tramite text, tramite_fecha date)
LANGUAGE sql
STABLE
SET search_path = homes, pg_catalog
AS $$
WITH inv AS (
  SELECT a.proyecto_id, a.investigacion_id AS inv_id, i.asunto_id
  FROM homes.proyecto_investigacion_actual a
  JOIN homes.proyecto_investigacion i ON i.id = a.investigacion_id
  WHERE a.proyecto_id = ANY (p_ids)
),
cand AS (
  -- Investigación: el trámite del LLM si es un código válido; si no, la regla.
  SELECT i.proyecto_id,
    CASE WHEN homes.radar_tramite_prioridad(d.raw_json->>'tramite') < 99 THEN d.raw_json->>'tramite'
         ELSE homes.radar_tramite_de(d.etiqueta, d.valor) END AS tramite,
    -- Misma fecha que el hito (hito_valido). Si el prompt llega a dar hecho_fecha, se añade en los dos sitios.
    homes.radar_fecha_hecho(d.valor, d.fuente_fecha, d.etiqueta, concat_ws(' ', d.fuente_nombre, d.fuente_url)) AS fecha,
    2 AS origen,
    ((d.confianza = 'alta')::int * 2 + (d.fuente_tipo = 'oficial')::int) AS peso,
    d.orden
  FROM inv i
  JOIN homes.proyecto_dato_extra d ON d.investigacion_id = i.inv_id
  LEFT JOIN homes.proyecto pp ON pp.id = i.proyecto_id
  WHERE d.publicable
    -- Mismas filas candidatas que hito_valido (20261209050000): una ficha sin hito válido no
    -- puede tener etapa por trámite. Cronología siempre; situación solo si su rótulo es un
    -- trámite o su valor narra un trámite con fecha completa.
    AND (d.bloque = 'cronologia'
      -- (+ desistimiento, anulación, archivo y caducidad: propuesto también para hito_valido)
      OR (d.bloque = 'situacion' AND d.etiqueta ~* 'aprob|aprov|public|informaci|licenc|adjudic|inicio|recepci|reparcel|urbaniz|exposici|desist|anula|archiv|caduc')
      OR (d.bloque = 'situacion'
          AND d.valor ~* 'aprob|aprov|public|informaci|licenc|adjudic|inicio de (las )?obras|recepci|reparcel|exposici|entrada en vigor|alegaci|sometid'
          AND translate(d.valor, '’‘', '''''''') ~* '\m\d{1,2} d[e''] ?(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre|gener|febrer|març|maig|juny|juliol|agost|setembre|novembre|desembre|xaneiro|febreiro|maio|xuño|xullo|setembro|outubro|novembro|decembro)'))
    -- Mismos filtros de exclusión que hito_valido (20261209050000), para que etapa e hito salgan
    -- de las mismas filas: sin rótulos de contexto ni previsiones…
    AND d.etiqueta !~* 'estado actual|situaci[oó]n actual|revisi[oó]n de la p[aá]gina|consulta (de|en|a)|fuente|documento|previsi|previst|prev[eé]'
    -- …sin prensa ni webs que no narren un trámite u obra…
    AND NOT (d.fuente_tipo IN ('prensa', 'web')
      AND d.etiqueta !~* 'aprob|aprov|public|informaci|licenc|licitaci|adjudic|inicio|obras|demoli|recepci|reparcel|exposici')
    -- …y sin trámites del plan general padre en un ámbito que no es el plan general.
    AND NOT (concat_ws(' ', d.etiqueta, d.valor) ~* 'revisi[oó]n (del|de las) (pgou|pgmo|plan general|normas)'
      AND concat_ws(' ', pp.denominacion, pp.bocm_title) !~* 'revisi[oó]n (del|de las) (pgou|pgmo|plan general|normas)|plan general|pgou|pgmo|normas subsidiarias')
  UNION ALL
  -- Trámites del extractor (boletín, visor municipal).
  SELECT x.proyecto_id, homes.radar_tramite_de(x.tramite, NULL), homes.radar_fecha(x.fecha), 1, 0, x.orden
  FROM homes.proyecto_tramite x
  WHERE x.proyecto_id = ANY (p_ids)
  UNION ALL
  -- Título del anuncio del boletín.
  SELECT p.id, homes.radar_tramite_de(p.bocm_title, NULL), p.bocm_pub_date, 0, 0, 0
  FROM homes.proyecto p
  WHERE p.id = ANY (p_ids) AND p.bocm_title IS NOT NULL
),
ultimo AS (
  SELECT DISTINCT ON (c.proyecto_id) c.proyecto_id, c.tramite, c.fecha
  FROM cand c
  WHERE c.tramite IS NOT NULL AND c.fecha IS NOT NULL AND c.fecha <= current_date
  -- A igual fecha (un documento que narra varios pasos), gana el trámite más avanzado.
  ORDER BY c.proyecto_id, c.fecha DESC, homes.radar_tramite_prioridad(c.tramite), c.origen DESC, c.peso DESC, c.orden DESC
)
SELECT u.proyecto_id,
  homes.radar_tramite_etapa(u.tramite, concat_ws(' ', a.titulo, p.denominacion, p.bocm_title)),
  u.tramite, u.fecha
FROM ultimo u
JOIN homes.proyecto p ON p.id = u.proyecto_id
LEFT JOIN inv i ON i.proyecto_id = u.proyecto_id
LEFT JOIN homes.asunto a ON a.id = i.asunto_id;
$$;

REVOKE ALL ON FUNCTION homes.radar_tramite_de(text, text) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION homes.radar_tramite_etapa(text, text) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION homes.radar_etapa_tramite(text, text, text) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION homes.radar_tramite_prioridad(text) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION homes.radar_plan_etapa(text[]) FROM PUBLIC, anon, authenticated;

-- radar_plan_calcular: base de prod + cambios 1, 2, 4 y 5.
CREATE OR REPLACE FUNCTION homes.radar_plan_calcular(p_ids text[])
 RETURNS SETOF homes.radar_ficha_plan
 LANGUAGE sql
 STABLE
 SET search_path TO 'homes', 'pg_catalog'
AS $function$
WITH inv AS (
  SELECT a.proyecto_id, i.id AS inv_id, i.resumen, i.huecos, i.investigado_at, i.asunto_id, i.tipo_entrada
  FROM homes.proyecto_investigacion_actual a
  JOIN homes.proyecto_investigacion i ON i.id = a.investigacion_id
  WHERE a.proyecto_id = ANY (p_ids)
),
dato AS (
  SELECT d.*,
    ((d.confianza = 'alta')::int * 2 + COALESCE(d.destacado, false)::int + (d.fuente_tipo = 'oficial')::int) AS peso
  FROM homes.proyecto_dato_extra d
  WHERE d.publicable AND d.investigacion_id IN (SELECT inv_id FROM inv)
),
hito_valido AS (
  -- Filas que pueden ser hito Y fijar la etapa (las mismas para los dos), con su fecha del HECHO
  -- (no la del documento que la cita) y su trámite calculados UNA sola vez por dato: radar_fecha_hecho
  -- y radar_tramite_de son lo caro del cálculo. Es la misma lógica que homes.radar_plan_etapa
  -- (que se mantiene para uso suelto); la prueba de integración comprueba que dan lo mismo.
  SELECT d.investigacion_id, i.proyecto_id, d.etiqueta, d.peso, d.orden,
    ((d.confianza = 'alta')::int * 2 + (d.fuente_tipo = 'oficial')::int) AS peso_etapa,
    -- (si el prompt llega a traer raw_json->>'hecho_fecha', añadirlo aquí y en radar_plan_etapa)
    homes.radar_fecha_hecho(d.valor, d.fuente_fecha, d.etiqueta, concat_ws(' ', d.fuente_nombre, d.fuente_url)) AS fecha,
    CASE WHEN homes.radar_tramite_prioridad(d.raw_json->>'tramite') < 99 THEN d.raw_json->>'tramite'
         ELSE homes.radar_tramite_de(d.etiqueta, d.valor) END AS tramite_cod,
    (d.etiqueta ~* 'aprob|aprov|public|informaci|licenc|adjudic|inicio de (las )?obras|recepci|reparcel|exposici|entrada en vigor|alegaci|sometid')::int AS es_tramite
  FROM dato d
  JOIN inv i ON i.inv_id = d.investigacion_id
  LEFT JOIN homes.proyecto pp ON pp.id = i.proyecto_id
  WHERE (d.bloque = 'cronologia'
      OR (d.bloque = 'situacion' AND d.etiqueta ~* 'aprob|aprov|public|informaci|licenc|adjudic|inicio|recepci|reparcel|urbaniz|exposici|desist|anula|archiv|caduc')
      -- situación con nombre genérico ("Estado de tramitación") pero con un trámite fechado al día en el texto
      OR (d.bloque = 'situacion'
          AND d.valor ~* 'aprob|aprov|public|informaci|licenc|adjudic|inicio de (las )?obras|recepci|reparcel|exposici|entrada en vigor|alegaci|sometid'
          AND translate(d.valor, '’‘', '''''''') ~* '\m\d{1,2} d[e''] ?(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre|gener|febrer|març|maig|juny|juliol|agost|setembre|novembre|desembre|xaneiro|febreiro|maio|xuño|xullo|setembro|outubro|novembro|decembro)'))
    AND d.etiqueta !~* 'estado actual|situaci[oó]n actual|revisi[oó]n de la p[aá]gina|consulta (de|en|a)|fuente|documento|previsi|previst|prev[eé]'
    -- prensa y webs solo cuentan si narran un trámite u obra, no noticias de contexto
    AND NOT (d.fuente_tipo IN ('prensa', 'web')
      AND d.etiqueta !~* 'aprob|aprov|public|informaci|licenc|licitaci|adjudic|inicio|obras|demoli|recepci|reparcel|exposici')
    -- trámites del plan general padre no son hitos de un ámbito que no es el plan general
    AND NOT (concat_ws(' ', d.etiqueta, d.valor) ~* 'revisi[oó]n (del|de las) (pgou|pgmo|plan general|normas)'
      AND concat_ws(' ', pp.denominacion, pp.bocm_title) !~* 'revisi[oó]n (del|de las) (pgou|pgmo|plan general|normas)|plan general|pgou|pgmo|normas subsidiarias')
),
hitos AS (
  SELECT DISTINCT ON (h.investigacion_id) h.investigacion_id, left(h.etiqueta, 120) AS hito, h.fecha AS hito_fecha, h.es_tramite
  FROM hito_valido h
  WHERE h.fecha IS NOT NULL AND h.fecha <= current_date
  -- desempate determinista: a igual fecha, el trámite antes que el contexto
  ORDER BY h.investigacion_id, h.fecha DESC, h.es_tramite DESC, h.peso DESC, h.orden DESC
),
-- Etapa: último trámite clasificado por fecha del hecho (investigación, proyecto_tramite y título
-- del boletín). A igual fecha, el más avanzado. Igual que homes.radar_plan_etapa.
etapa_cand AS (
  SELECT h.proyecto_id, h.tramite_cod AS tramite, h.fecha, 2 AS origen, h.peso_etapa AS peso, h.orden
  FROM hito_valido h
  UNION ALL
  SELECT x.proyecto_id, homes.radar_tramite_de(x.tramite, NULL), homes.radar_fecha(x.fecha), 1, 0, x.orden
  FROM homes.proyecto_tramite x
  WHERE x.proyecto_id = ANY (p_ids)
  UNION ALL
  SELECT p.id, homes.radar_tramite_de(p.bocm_title, NULL), p.bocm_pub_date, 0, 0, 0
  FROM homes.proyecto p
  WHERE p.id = ANY (p_ids) AND p.bocm_title IS NOT NULL
),
etapa_ultimo AS (
  SELECT DISTINCT ON (c.proyecto_id) c.proyecto_id, c.tramite, c.fecha
  FROM etapa_cand c
  WHERE c.tramite IS NOT NULL AND c.fecha IS NOT NULL AND c.fecha <= current_date
  ORDER BY c.proyecto_id, c.fecha DESC, homes.radar_tramite_prioridad(c.tramite), c.origen DESC, c.peso DESC, c.orden DESC
),
etapa_tramite AS (
  SELECT u.proyecto_id,
    homes.radar_tramite_etapa(u.tramite, concat_ws(' ', a.titulo, p.denominacion, p.bocm_title)) AS etapa
  FROM etapa_ultimo u
  JOIN homes.proyecto p ON p.id = u.proyecto_id
  LEFT JOIN inv i ON i.proyecto_id = u.proyecto_id
  LEFT JOIN homes.asunto a ON a.id = i.asunto_id
),
cifras AS (
  SELECT * FROM homes.radar_plan_cifras(ARRAY(SELECT inv_id FROM inv))
),
tramite AS (
  SELECT DISTINCT ON (t.proyecto_id) t.proyecto_id, t.fecha, t.tramite
  FROM (SELECT x.proyecto_id, homes.radar_fecha(x.fecha) AS fecha, x.tramite, x.orden FROM homes.proyecto_tramite x WHERE x.proyecto_id = ANY (p_ids)) t
  WHERE t.fecha <= current_date
  ORDER BY t.proyecto_id, t.fecha DESC, t.orden DESC
),
base AS (
  SELECT
    p.id,
    COALESCE(NULLIF(btrim(a.titulo), ''), NULLIF(btrim(p.denominacion), ''), NULLIF(btrim(p.bocm_title), ''), p.id) AS titulo_bruto,
    COALESCE(m.nombre, p.municipio) AS municipio,
    p.municipio_slug,
    COALESCE(rp.provincia, rp2.provincia, m.provincia) AS provincia,
    i.asunto_id,
    a.tipo AS asunto_tipo,
    pa.titulo AS operacion,
    COALESCE(p.lat, p.centroid_lat) AS lat_ambito,
    COALESCE(p.lng, p.centroid_lng) AS lng_ambito,
    m.lat AS lat_municipio,
    m.lng AS lng_municipio,
    homes.radar_ubicacion_precisa(p.coord_source, p.has_geometry) AS ubicacion_precisa,
    concat_ws(' ', p.tipo_figura, p.figura_codigo, p.tipo_legal, a.tipo, i.tipo_entrada) AS tipo_texto,
    p.fase_normalizada,
    COALESCE(NULLIF(p.enlace, ''), NULLIF(p.visor_url, ''), NULLIF(p.bocm_pdf_url, '')) AS enlace,
    i.inv_id, i.resumen, i.huecos, i.investigado_at,
    c.viviendas, c.viviendas_texto, c.superficie_m2, c.edificabilidad_m2,
    COALESCE(c.promotor, NULLIF(btrim(p.bocm_promotor), '')) AS promotor,
    CASE WHEN c.promotor IS NOT NULL THEN c.promotor_rol WHEN NULLIF(btrim(p.bocm_promotor), '') IS NOT NULL THEN 'Promotor' END AS promotor_rol,
    c.constructor, c.programa, COALESCE(c.datos, 0) AS datos,
    et.etapa AS etapa_tramite,
    hito.fecha AS hito_fecha,
    hito.etiqueta AS hito
  FROM homes.proyecto p
  LEFT JOIN homes.municipio m ON m.slug = p.municipio_slug
  LEFT JOIN inv i ON i.proyecto_id = p.id
  LEFT JOIN homes.radar_municipio_provincia rp ON rp.slug = p.municipio_slug
  LEFT JOIN homes.radar_municipio_provincia rp2 ON p.municipio_slug IS NULL AND rp2.slug = lower(regexp_replace(p.municipio, '\s+', '-', 'g'))
  LEFT JOIN homes.asunto a ON a.id = i.asunto_id
  LEFT JOIN homes.asunto pa ON pa.id = a.padre_id
  LEFT JOIN cifras c ON c.investigacion_id = i.inv_id
  LEFT JOIN hitos hc ON hc.investigacion_id = i.inv_id
  LEFT JOIN tramite t ON t.proyecto_id = p.id
  LEFT JOIN etapa_tramite et ON et.proyecto_id = p.id
  LEFT JOIN LATERAL (
    -- prioridad: la fecha más reciente; a igual fecha, el trámite que narra la investigación
    -- (como hacía prod, donde ganaba la investigación), luego el dato estructurado del expediente
    -- (trámite, aprobación, boletín) y al final el contexto de la investigación. La fecha del
    -- portal municipal solo entra como respaldo, cuando no hay ninguna otra.
    SELECT x.fecha, x.etiqueta FROM (VALUES
      (hc.hito_fecha, hc.hito, CASE WHEN hc.es_tramite = 1 THEN 1 ELSE 5 END, 1),
      (t.fecha, t.tramite, 2, 1),
      (CASE WHEN homes.radar_fecha(p.fecha_aprob) <= current_date THEN homes.radar_fecha(p.fecha_aprob) END, 'Aprobación', 3, 1),
      (CASE WHEN p.bocm_pub_date <= current_date THEN p.bocm_pub_date END, 'Publicación en boletín oficial', 4, 1),
      (CASE WHEN homes.radar_fecha(p.raw_features_json::jsonb->>'fecha') <= current_date
             AND (p.raw_features_json::jsonb->>'fecha') !~ '-01-01$'
            THEN homes.radar_fecha(p.raw_features_json::jsonb->>'fecha') END,
       'Fecha en el portal municipal', 9, 0)
    ) AS x(fecha, etiqueta, prioridad, principal)
    WHERE x.fecha IS NOT NULL
    ORDER BY x.principal DESC, x.fecha DESC, x.prioridad
    LIMIT 1
  ) hito ON true
  WHERE p.id = ANY (p_ids)
),
texto AS (
  SELECT b.*,
    translate(lower(COALESCE(b.hito, '')), 'áéíóúàèìòùäëïöüâêîôûñç·', 'aeiouaeiouaeiouaeiounc') AS t_hito,
    translate(lower(concat_ws(' ', b.tipo_texto, b.titulo_bruto)), 'áéíóúàèìòùäëïöüâêîôûñç·', 'aeiouaeiouaeiouaeiounc') AS t_fase,
    translate(lower(concat_ws(' ', b.titulo_bruto, b.programa, left(b.resumen, 700))), 'áéíóúàèìòùäëïöüâêîôûñç', 'aeiouaeiouaeiouaeiounc') AS t_uso,
    translate(lower(concat_ws(' ', b.titulo_bruto, b.tipo_texto)), 'áéíóúàèìòùäëïöüâêîôûñç', 'aeiouaeiouaeiouaeiounc') AS t_titulo
  FROM base b
),
fichas AS (
SELECT
  t.id,
  CASE
    WHEN t.titulo_bruto ~* '\.(pdf|docx?|dwg|zip)\s*$|^https?://|^[A-Z0-9_ .\-/]{1,14}$|_[A-Za-z0-9]+_|^fichero\.'
      AND t.resumen IS NOT NULL
      THEN left(regexp_replace(split_part(t.resumen, '. ', 1), '\s+', ' ', 'g'), 140)
    ELSE left(regexp_replace(t.titulo_bruto, '\s+', ' ', 'g'), 180)
  END AS titulo,
  CASE
    WHEN t.inv_id IS NULL THEN 'registro'
    WHEN t.asunto_tipo = 'documento' THEN 'documento'
    ELSE 'operacion'
  END AS clase,
  t.municipio, t.municipio_slug, t.provincia,
  -- Punto: el del proyecto, salvo que sea aproximado y caiga a más de 20 km del
  -- municipio (geocodificación del nombre equivocada): entonces, el del municipio.
  CASE WHEN t.lat_ambito IS NOT NULL AND (t.ubicacion_precisa OR t.lat_municipio IS NULL
      OR homes.haversine_m(t.lng_ambito, t.lat_ambito, t.lng_municipio, t.lat_municipio) <= 20000)
    THEN t.lat_ambito ELSE t.lat_municipio END AS lat,
  CASE WHEN t.lat_ambito IS NOT NULL AND (t.ubicacion_precisa OR t.lat_municipio IS NULL
      OR homes.haversine_m(t.lng_ambito, t.lat_ambito, t.lng_municipio, t.lat_municipio) <= 20000)
    THEN t.lng_ambito ELSE t.lng_municipio END AS lng,
  -- Exacta solo con evidencia de precisión (geometría del ámbito o coordenada de la fuente).
  -- Tampoco es exacto el centroide de portal compartido por 15 o más ámbitos del municipio
  -- (homes.radar_punto_generico, migración de la sesión de ubicación, aplicada antes que esta).
  (t.lat_ambito IS NOT NULL AND t.ubicacion_precisa
    AND NOT EXISTS (SELECT 1 FROM homes.radar_punto_generico g WHERE g.lat = t.lat_ambito AND g.lng = t.lng_ambito)) AS ubicacion_exacta,
  -- Etapa del último trámite por fecha del hecho (homes.radar_plan_etapa); respaldo: fase del boletín.
  COALESCE(
    t.etapa_tramite,
    CASE
      WHEN t.fase_normalizada = 'urbanizacion' THEN 'Urbanización'
      WHEN t.fase_normalizada = 'gestion' THEN 'Gestión'
      WHEN t.fase_normalizada = 'aprobacion_definitiva' THEN 'Aprobado'
      WHEN t.fase_normalizada IN ('aprobacion_inicial', 'aprobacion_provisional', 'informacion_publica', 'en_tramitacion') THEN 'En tramitación'
      WHEN t.t_fase ~ 'proyecto de urbanizacion|projecte d.urbanitzacio' THEN 'Urbanización'
      WHEN t.t_fase ~ 'reparcel|junta de compensacion|estatutos y bases' THEN 'Gestión'
    END,
    'Otros trámites'
  ) AS etapa,
  CASE
    WHEN t.t_titulo ~ 'estudio de detalle|estudi de detall' THEN 'Estudio de detalle'
    WHEN t.t_titulo ~ 'plan parcial|pla parcial' THEN 'Plan parcial'
    WHEN t.t_titulo ~ 'plan especial|pla especial' THEN 'Plan especial'
    WHEN t.t_titulo ~ 'reparcel|compensacio|estatutos|equidistribucion' THEN 'Gestión urbanística'
    WHEN t.t_titulo ~ 'proyecto de urbanizacion|projecte d.urbanitzacio' THEN 'Proyecto de urbanización'
    WHEN t.t_titulo ~ 'plan general|pgou|pgom|normas subsidiarias|modificacion puntual|modificacio puntual|planeamiento general' THEN 'Plan general'
    WHEN t.t_titulo ~ 'catalogo|cataleg|proteccion' THEN 'Catálogo y protección'
    WHEN t.t_titulo ~ 'licencia' THEN 'Licencia'
    WHEN t.t_titulo ~ 'convenio' THEN 'Convenio'
    WHEN t.t_titulo ~ 'evaluacion ambiental|informe ambiental' THEN 'Evaluación ambiental'
  END AS instrumento,
  array_remove(ARRAY[
    CASE WHEN t.viviendas > 0 OR t.t_uso ~ 'viviendas?|residencial|habitatges?' THEN 'Residencial' END,
    CASE WHEN t.t_uso ~ 'hotel|hospedaje|apartamentos turisticos' THEN 'Hotelero' END,
    CASE WHEN t.t_uso ~ 'oficinas|terciari|comercial' THEN 'Terciario' END,
    CASE WHEN t.t_uso ~ 'industrial|logistic|naves?' THEN 'Industrial y logístico' END,
    CASE WHEN t.t_uso ~ 'equipamiento|dotacional|educativ|sanitari|deportiv|colegio|centro de salud' THEN 'Dotacional' END,
    CASE WHEN t.t_uso ~ 'fotovoltaic|eolic|subestacion|planta solar|energia renovable' THEN 'Energía' END
  ], NULL) AS usos,
  t.viviendas, t.superficie_m2, t.edificabilidad_m2,
  t.promotor IS NOT NULL AS tiene_promotor,
  t.hito, t.hito_fecha,
  t.inv_id,
  (t.t_titulo !~ 'plazas? de |puestos? de |concurso (general )?de meritos|oferta de empleo|bolsa de (trabajo|empleo)|proceso selectivo|oposicion|pleno (ordinario|extraordinario)|convocatoria (de )?pleno|plantilla|presupuesto|ordenanza fiscal|higiene|limpieza|residuos|ruidos?|tenencia de animales|trafico|mercadillo|venta ambulante|precio publico|tasas? (por|de) |impuesto|padron|subvencion|ayudas? (a|al|para) |becas?|campamento|calendario|fiestas|festejos|recogida de|archivo historico|plan de emergencia|policia local|cementerio|elecciones|mesa de contratacion|natalidad|cambio climatico|accion por el clima|movilidad|igualdad|plan estrategico|plan de accion|plan local de|agenda urbana'
    AND (t.t_titulo ~ 'plan (general|parcial|especial|de ordenacion|de sectorizacion|director|de reforma|de mejora|de actuacion)|pla (general|parcial|especial)|planeamiento|pgou|pgom|pgo |urban|normas subsidiarias|normas urbanisticas|estudio de detalle|reparcel|compensacion|edific|vivienda|habitatge|licencia|obras?|parcela|sector|ambito|suelo|actuacion|calificacion|catalogo|nave|hotel|turistic|industrial|logistic|equipamiento|fotovoltaic|eolic|parque|convenio|ordenacion|modificacion|ape\.|ue[ .-]|sau|plan parcial|plan especial'
      OR t.viviendas IS NOT NULL OR t.edificabilidad_m2 IS NOT NULL)) IS TRUE AS es_urbanismo,
  ((t.viviendas IS NOT NULL OR t.superficie_m2 IS NOT NULL OR t.edificabilidad_m2 IS NOT NULL)::int
    + (t.promotor IS NOT NULL)::int + (t.hito_fecha IS NOT NULL)::int + (t.resumen IS NOT NULL)::int
    + (t.lat_ambito IS NOT NULL)::int) AS completitud,
  left(translate(lower(concat_ws(' ', t.titulo_bruto, t.municipio, t.provincia, t.promotor, t.constructor, t.id, left(t.resumen, 1500))),
    'áéíóúàèìòùäëïöüâêîôûñç', 'aeiouaeiouaeiouaeiounc'), 600) AS buscar,
  t.asunto_id,
  1 AS reglas,
  now() AS generado_at
FROM texto t
)
SELECT f.*,
  (f.asunto_id IS NULL OR row_number() OVER (PARTITION BY f.asunto_id
    ORDER BY f.completitud DESC, f.hito_fecha DESC NULLS LAST, f.id) = 1) AS principal
FROM fichas f
$function$;
REVOKE ALL ON FUNCTION homes.radar_plan_calcular(text[]) FROM PUBLIC, anon, authenticated;

-- radar_detalle: base de prod + cambio 3.
CREATE OR REPLACE FUNCTION homes.radar_detalle(p_id text)
 RETURNS jsonb
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO 'homes', 'pg_catalog'
 SET statement_timeout TO '20s'
AS $function$
  SELECT CASE WHEN f.fuente = 'anuncio' THEN jsonb_build_object(
    'tarjeta', homes.radar_tarjeta(f),
    'investigacion', NULL,
    'tramites', COALESCE((
      SELECT jsonb_agg(jsonb_build_object('fecha', x.fecha, 'tramite', x.tramite, 'organo', x.organo, 'url', a.enlace) ORDER BY x.fecha DESC)
      FROM homes.radar_anuncio a
      CROSS JOIN LATERAL (VALUES
        (a.hito_fecha, 'Publicado en el tablón de anuncios', 'Sede electrónica ' || COALESCE(a.sede, '')),
        (a.fecha_fin, 'Fin del plazo de exposición', NULL)
      ) AS x(fecha, tramite, organo)
      WHERE a.id = f.id AND x.fecha IS NOT NULL
    ), '[]'::jsonb)
  ) WHEN f.fuente = 'licencia' THEN jsonb_build_object(
    'tarjeta', homes.radar_tarjeta(f),
    'investigacion', NULL,
    'tramites', COALESCE((
      SELECT jsonb_agg(ev ORDER BY ev->>'fecha' DESC)
      FROM homes.radar_licencia l, jsonb_array_elements(l.eventos) ev
      WHERE l.id = f.id AND l.eventos IS NOT NULL
    ), (
      SELECT jsonb_agg(jsonb_build_object('fecha', x.fecha, 'tramite', x.tramite, 'organo', x.organo, 'url', l.enlace) ORDER BY x.fecha DESC)
      FROM homes.radar_licencia l
      CROSS JOIN LATERAL (VALUES
        (l.fecha_concesion, CASE WHEN l.tipo = 'Primera ocupación' THEN 'Primera ocupación concedida' ELSE 'Licencia concedida' END, l.fuente_nombre),
        (l.fecha_solicitud, CASE WHEN l.tipo_expediente ~* '^declaraci' THEN 'Declaración responsable presentada' ELSE 'Solicitud de licencia' END, l.fuente_nombre)
      ) AS x(fecha, tramite, organo)
      WHERE l.id = f.id AND x.fecha IS NOT NULL
    ), '[]'::jsonb)
  ) ELSE jsonb_build_object(
    'tarjeta', homes.radar_tarjeta(f),
    -- Cada dato lleva su fecha del HECHO (fechaHecho), además de la del documento (fuenteFecha).
    'investigacion', (
      SELECT x.inv || jsonb_build_object('datos', COALESCE((
        SELECT jsonb_agg(e || jsonb_build_object('fechaHecho',
                 homes.radar_fecha_hecho(e->>'valor', homes.radar_fecha(e->>'fuenteFecha'), e->>'etiqueta', concat_ws(' ', e->>'fuenteNombre', e->>'fuenteUrl'))) ORDER BY o)
        FROM jsonb_array_elements(x.inv->'datos') WITH ORDINALITY AS d(e, o)), '[]'::jsonb))
      FROM (SELECT homes.get_proyecto_info_extra(f.id) AS inv) x
      WHERE x.inv IS NOT NULL
    ),
    'tramites', COALESCE((
      SELECT jsonb_agg(jsonb_build_object('fecha', homes.radar_fecha(t.fecha), 'tramite', t.tramite, 'organo', t.organo, 'url', t.visor_url)
        ORDER BY homes.radar_fecha(t.fecha) DESC NULLS LAST, t.orden DESC)
      FROM homes.proyecto_tramite t WHERE t.proyecto_id = f.id
    ), '[]'::jsonb)
  ) END
  FROM homes.radar_ficha f
  WHERE f.id = p_id;
$function$;
