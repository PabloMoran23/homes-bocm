-- Radar: cifras válidas que las reglas de 20261209050000 quitaban de más (contraste del 6-dic-2026).
--
-- Contrastado con la copia previa al recálculo: de 430 fichas que perdieron viviendas,
--   * ~97 eran cifras oficiales vigentes descartadas como «histórica» por la palabra «remanente»
--     (fichas e informes municipales de edificabilidad remanente de Madrid: lo que queda por construir);
--   * 89 caían por «coherencia» con umbrales de 4 × de techo sobre suelo y 300 viviendas/ha, que
--     descartan solares urbanos normales (5 plantas = 5 × de techo; 300-600 viv/ha netas en parcela).
--     Ejemplo verificado a mano: Cartagena, 162,90 m² de parcela y 730,90 m² edificables.
-- Cambios (sobre las definiciones de prod, no de main):
--   * radar_cifra_motivo: «remanente» deja de ser cifra histórica.
--   * radar_plan_cifras: una cifra «remanente» solo se elige si no hay otra válida del mismo campo;
--     incoherencia desde 10 × de techo sobre suelo (se quitan superficie y edificabilidad, como antes)
--     y desde 1.000 viviendas/ha, donde solo se quita la superficie (es la de otro ámbito); las
--     viviendas se quedan; menos de 20 m² de techo por vivienda quita la edificabilidad (suele ser parcial).
--   * radar_cifra_motivo además: superficie «útil» o «por vivienda» no es suelo; viviendas «anteriores
--     al derribo» o derribadas son cifra histórica.
-- No cambia radar_plan_calcular. Recalcular las fichas afectadas con db/radar_ficha_backfill.py
-- (estado con la lista de ids) para que radar_estado se fije sin avisos.

CREATE OR REPLACE FUNCTION homes.radar_cifra_motivo(p_campo text, p_clave text, p_valor_numero double precision, p_unidad text, p_etiqueta text, p_valor text)
 RETURNS text
 LANGUAGE sql
 IMMUTABLE PARALLEL SAFE
 SET search_path TO 'pg_catalog'
AS $function$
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
  WHEN p_campo = 'superficie' AND x.et ~ 'edificab|techo|construid|edificad|sostre|constru[iï]t|edificat|\m[uú]til\M|por vivienda|por habitatge'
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
  WHEN p_campo = 'viviendas' AND x.ev ~ 'anterior? al derribo|anterior a la demolici|derribad|demolid|enderrocad'
    THEN 'cifra histórica o anulada'
  WHEN x.et ~ '\moriginal\M' OR x.ev ~ ('anulad|anul·l|derogad|hist[oòó]ric|ordenaci[oó]n (anterior|previa|original)|planeamiento anterior'
             || '|plan parcial (de (19|20)[0-9][0-9]|original)|preexistent|no es una cifra nueva'
             || '|no acredita (la )?edificabilidad vigente|antes del|situaci[oó]n anterior|no (es la )?cifra actual')
    THEN 'cifra histórica o anulada'
END
FROM x
$function$;
REVOKE ALL ON FUNCTION homes.radar_cifra_motivo(text, text, double precision, text, text, text) FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION homes.radar_plan_cifras(p_inv_ids bigint[])
 RETURNS TABLE(investigacion_id bigint, viviendas double precision, viviendas_texto text, superficie_m2 double precision, edificabilidad_m2 double precision, promotor text, promotor_rol text, constructor text, programa text, datos bigint, cifras_revision text[])
 LANGUAGE sql
 STABLE
 SET search_path TO 'homes', 'pg_catalog'
AS $function$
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
    homes.radar_cifra_motivo(c.campo, d.clave, d.valor_numero, d.unidad, d.etiqueta, d.valor) AS motivo,
    (lower(COALESCE(d.etiqueta, '') || ' ' || COALESCE(d.valor, '')) ~ 'remanente') AS remanente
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
    (array_agg(k.v ORDER BY k.remanente, k.peso DESC, k.fuente_fecha DESC NULLS LAST, k.orden) FILTER (WHERE k.campo = 'viviendas' AND k.motivo IS NULL))[1] AS viviendas,
    (array_agg(left(k.valor, 220) ORDER BY k.remanente, k.peso DESC, k.fuente_fecha DESC NULLS LAST, k.orden) FILTER (WHERE k.campo = 'viviendas' AND k.motivo IS NULL))[1] AS viviendas_texto,
    (array_agg(k.v ORDER BY k.remanente, k.peso DESC, k.fuente_fecha DESC NULLS LAST, k.orden) FILTER (WHERE k.campo = 'superficie' AND k.motivo IS NULL))[1] AS superficie_m2,
    (array_agg(k.v ORDER BY k.remanente, k.peso DESC, k.fuente_fecha DESC NULLS LAST, k.orden) FILTER (WHERE k.campo = 'edificabilidad' AND k.motivo IS NULL))[1] AS edificabilidad_m2,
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
    (e.edificabilidad_m2 > 10 * e.superficie_m2) IS TRUE AS techo_incoherente,
    (e.viviendas / (e.superficie_m2 / 1e4) > 1000) IS TRUE AS densidad_incoherente,
    (e.edificabilidad_m2 / e.viviendas < 20) IS TRUE AS techo_vivienda_incoherente
  FROM elegida e
)
SELECT r.investigacion_id,
  c.viviendas,
  c.viviendas_texto,
  CASE WHEN c.techo_incoherente OR c.densidad_incoherente THEN NULL ELSE c.superficie_m2 END,
  CASE WHEN c.techo_incoherente OR c.techo_vivienda_incoherente THEN NULL ELSE c.edificabilidad_m2 END,
  r.promotor, r.promotor_rol, r.constructor, r.programa, r.datos,
  NULLIF(COALESCE(c.rechazos, '{}')
    || CASE WHEN c.techo_incoherente THEN ARRAY['coherencia: edificabilidad > 10 × superficie'] ELSE '{}' END
    || CASE WHEN c.densidad_incoherente THEN ARRAY['coherencia: más de 1000 viviendas/ha (se quita la superficie)'] ELSE '{}' END
    || CASE WHEN c.techo_vivienda_incoherente THEN ARRAY['coherencia: menos de 20 m² de techo por vivienda (se quita la edificabilidad)'] ELSE '{}' END, '{}')
FROM resto r
LEFT JOIN coherencia c ON c.investigacion_id = r.investigacion_id
$function$;
REVOKE ALL ON FUNCTION homes.radar_plan_cifras(bigint[]) FROM PUBLIC, anon, authenticated;
