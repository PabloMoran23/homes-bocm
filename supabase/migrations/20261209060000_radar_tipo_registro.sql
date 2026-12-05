-- Tipo de registro de cada ficha de Radar (auditoría del 5-dic-2026).
--
-- Una de cada cuatro fichas de planeamiento marcadas como «operación» no lo era (suplementos de
-- crédito, quioscos, la Junta de Gobierno, tarifas de agua...). No se oculta nada: cada ficha lleva
-- un tipo de una lista cerrada ('urbanistica', 'obra', 'actividad', 'patrimonio', 'normativa', 'otro') que el cliente ve y por el que filtra.
--
--   * homes.radar_tipo: tipo por ficha y origen (regla | provisional | llm | manual). Las filas
--     llm/manual (clasificación por lotes en local, analisis/tipo/) se respetan mientras no cambie
--     el título (huella = md5 del título).
--   * homes.radar_tipo_de: reglas deterministas generadas por analisis/tipo/reglas.py (tipo-2026-12-05.3).
--   * homes.radar_tipificar(ids): calcula el tipo de esas fichas; lo llama homes.radar_etiquetar,
--     así que entra en todos los refrescos sin redefinir radar_refrescar ni radar_plan_calcular.
--   * homes.radar_indice: columnas tipo y expediente. «operacion» pasa a ser expediente principal de
--     tipo urbanística u obra; etapa solo en urbanística y obra; instrumento vaciado si es de otro tipo.
--   * homes.radar_buscar: filtro «tipos» (lista) y el tipo en cada tarjeta y punto del mapa. Sin
--     «tipos», operaciones urbanísticas y licencias u obras, como antes. Con ids y soloIds (avisos)
--     también se aplican operación y tipos: cada búsqueda guardada decide de qué tipos avisa.
--     (Qué fichas generan eventos lo amplía 20261209070000.)
--
-- Carga inicial: analisis/tipo/subir.py (por tandas, fuera de :38-:50).

BEGIN;

CREATE TABLE IF NOT EXISTS homes.radar_tipo (
  id text PRIMARY KEY,
  tipo text NOT NULL CHECK (tipo IN ('urbanistica', 'obra', 'actividad', 'patrimonio', 'normativa', 'otro')),
  origen text NOT NULL CHECK (origen IN ('regla', 'provisional', 'llm', 'manual')),
  motivo text,
  version text,
  huella text,
  actualizado_at timestamptz NOT NULL DEFAULT now()
);
REVOKE ALL ON homes.radar_tipo FROM PUBLIC, anon, authenticated;
GRANT SELECT ON homes.radar_tipo TO service_role;
CREATE INDEX IF NOT EXISTS radar_tipo_origen ON homes.radar_tipo (origen) WHERE origen = 'provisional';

ALTER TABLE homes.radar_indice ADD COLUMN IF NOT EXISTS tipo text;
ALTER TABLE homes.radar_indice ADD COLUMN IF NOT EXISTS expediente boolean NOT NULL DEFAULT false;

-- Tipo al que pertenece cada instrumento del extractor (NULL = neutro, p. ej. «Anuncio municipal»).
CREATE OR REPLACE FUNCTION homes.radar_tipo_instrumento(p text)
RETURNS text LANGUAGE sql IMMUTABLE PARALLEL SAFE
AS $f$ SELECT CASE p WHEN 'Plan general' THEN 'urbanistica' WHEN 'Plan especial' THEN 'urbanistica' WHEN 'Plan parcial' THEN 'urbanistica' WHEN 'Estudio de detalle' THEN 'urbanistica' WHEN 'Gestión urbanística' THEN 'urbanistica' WHEN 'Convenio' THEN 'urbanistica' WHEN 'Proyecto de urbanización' THEN 'urbanistica' WHEN 'Catálogo y protección' THEN 'urbanistica' WHEN 'Vivienda protegida' THEN 'urbanistica' WHEN 'Evaluación ambiental' THEN 'urbanistica' WHEN 'Licencia' THEN 'obra' WHEN 'Certificado energético' THEN 'obra' WHEN 'Cédula de habitabilidad' THEN 'obra' WHEN 'Licitación de obra' THEN 'obra' WHEN 'Adjudicación de obra' THEN 'obra' WHEN 'Licencia de actividad' THEN 'actividad' WHEN 'Venta de suelo y patrimonio' THEN 'patrimonio' WHEN 'Expropiación' THEN 'patrimonio' WHEN 'Ordenanza' THEN 'normativa' END $f$;
REVOKE ALL ON FUNCTION homes.radar_tipo_instrumento(text) FROM PUBLIC, anon, authenticated;

-- Generado por analisis/tipo/reglas.py (tipo-2026-12-05.3): no editar a mano.
-- Normalización propia del tipo (no se toca homes.radar_norm, que usan las etiquetas).
CREATE OR REPLACE FUNCTION homes.radar_tipo_norm(p text)
RETURNS text LANGUAGE sql IMMUTABLE PARALLEL SAFE
AS $f$ SELECT regexp_replace(translate(lower(normalize(COALESCE(p, ''), NFC)), 'áéíóúàèìòùäëïöüâêîôûñç·_', 'aeiouaeiouaeiouaeiounc. '), '\s+', ' ', 'g'); $f$;
REVOKE ALL ON FUNCTION homes.radar_tipo_norm(text) FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION homes.radar_tipo_ajeno(p text)
RETURNS text[] LANGUAGE sql IMMUTABLE PARALLEL SAFE
SET search_path = homes, pg_catalog
AS $f$
  SELECT ARRAY[a.tipo, substring(p FROM '(' || a.patron || ')')] FROM (VALUES
    (0, 'actividad', '\ycalificacion ambiental|\yl?licencia (municipal )?de (actividad|apertura|funcionamiento)|\yl?licencia ambiental|\yactividad(es)? clasificada|\yautorizacion ambiental|\yevaluacion de impacto ambiental (ordinaria|simplificada)? ?(del|de la|de un|de una) (proyecto|instalacion|explotacion|planta|parque|linea)|\ydeclaracion de impacto ambiental (del|de la) (proyecto|instalacion|planta|parque|linea)|\ycomunicacion ambiental|\yapertura de (establecimiento|actividad)|\yestablecimiento de hosteleria|\y(planta|instalacion|huerto|parque|central) (solar )?(fotovoltaic|solar|eolic|de biogas|de biometano|de hidrogeno|termosolar)|\yfotovoltaic|\yaerogenerador|\yeolic|\ylinea(s)? (electrica|aerea|subterranea|de (alta|media|baja) tension|de evacuacion)|\ysubestacion|\ycentro de transformacion|\ykv\y|\ygasoducto|\yautorizacion de vertido|\yvertidos? (de|a) (aguas|cauce)|\yexplotacion (minera|ganadera|porcina|avicola|agricola)|\ygranja(s)? (avicola|porcina|de (cerdos|gallinas|pollos|vacuno|porcino))|\yexplotacion de (la |una )?(cantera|gravera)|\yaprovechamiento de aguas|\yconcesion de aguas|\yhidrogeno|\ymetanol|\ybiomasa|\ybiogas|\yantena|\ytelefonia movil|\yfibra optica'),
    (1, 'otro', '\ypresupuest|\ycredito(s)? (extraordinario|extraordinarios)|\ysuplemento(s)? de credito|\ysuplement de credit|\ymodificacio de credit|\ycredit extraordinari|\ydomiciliacion|\ytributos|\ymodificacion(es)? (presupuestaria|de credito)|\ytransferencia(s)? de credito|\ycuenta general|\yremanente|\yplantilla (de personal|organica|municipal)|\yrelacion de puestos|\yrpt\y|\yretribucion|\yproceso selectivo|\yprocedimiento selectivo|\yoferta (publica )?de empleo|\ybolsa de (trabajo|empleo)|\yconvocatoria (de|del|para) (una|la|las|el|\d)|\yplaza(s)? de (tecnic|auxiliar|administrativ|agente|policia|operari|arquitect|ingenier|letrad|conserje|peon|oficial|monitor)|\yoposicion(es)?\y|\yconcurso[- ]oposicion|\ynombramiento|\ycese\y|\ytoma de posesion|\yjunta de gobierno|\ydelegacion(es)? de (competencias|atribuciones|funciones)|\yteniente(s)? de alcalde|\yregimen de sesiones|\ysesion (ordinaria|extraordinaria)|\ypleno (ordinario|extraordinario)|\yconvocatoria del pleno|\yorden del dia|\yactas?\y (de|del) (pleno|sesion)|\yjuez de paz|\yelecciones|\ypadron(es)? (municipal|de habitantes|fiscal|cobratori|de (la )?tasa|tasa|\d{4})|\ytasa(s)? (por|de|del)\y|\yordenanza(s)? fiscal|\yordenanca fiscal|\ytaxa\y|\yimpost (sobre|de)|\yimpuesto|\yprecio(s)? public|\ytarifa|\ytaxi|\yauto-?taxi|\ycementerio|\yfunerari|\ynicho|\ysepultura|\ysubvencion|\yayudas? (para|a|de) (la|el|los|las)? ?(contratacion|familias|asociaciones|deportistas|alquiler|estudiantes|emprendedores|comercio|autonomos)|\ybecas?\y|\yfiestas?\y|\yfestejos|\ycarnaval|\yconcierto|\ycuentacuentos|\ymasterclass|\yexposicion (de pintura|fotografica)|\ytaller(es)? de (empleo|formacion|lectura|pintura|teatro|musica|cocina|manualidades|memoria)|\ycurso de|\yjornadas?\y|\ysemana (cultural|santa)|\yferia (de|del)|\ymercadillo|\yventa ambulante|\yvehiculo(s)? (abandonad|en situacion de abandono)|\ynotificacion(es)? (fallida|por comparecencia|infructuosa)|\yedicto de notificacion|\yexpediente sancionador|\ysancion(es)?\y|\ymultas?\y|\yrecurso de reposicion|\ycontrato (de|del) (suministro|servicio)|\ysuministro de|\yservicio(s)? de (limpieza|recogida|ayuda a domicilio|transporte|comedor|socorrismo|mantenimiento|conserjeria)|\yrecogida de residuos|\yexplotacion del bar|\ybar (de|del) (la|las|el|los)? ?(piscina|polideportivo|hogar)|\yproteccion civil|\yvoluntari(os|ado)\y|\yhonores y distinciones|\yhijo predilecto|\yhermanamiento|\yproceso participativo de presupuestos|\ypresupuestos participativos|\ycurso(s)? (gratuito|de|online)|\yformacion (gratuita|para|en)|\ybases del concurso|\yconcurso (de|del) (paellas|fotografia|dibujo|pintura|carteles|belenes|disfraces|relatos|cuentos)|\ycobranza|\yrecaudacion|\ypadron fiscal|\yplantilla|\ybandera|\yescudo|\ycarta de servicios|\yguardia urbana|\ypolicia local|\yextraescolar|\yplazas disponibles|\yinscripcion|\ymatricula|\yescuela (de musica|municipal de)|\yexaltacion|\ytribunal de cuentas|\yinmatriculacion|\yautoliquidacion|\yplan (local )?de emergencia|\yproteccion civil|\yduprocim|\yagenda (urbana|2030)|\ymovilidad (urbana )?sostenible|\ypmus\y|\yenergia sostenible|\ypaes\y|\yigualdad|\yconciliacion|\yjuventud|\ydeportes?\y'),
    (2, 'normativa', '\yordenanza|\yordenanca|\yreglamento|\yreglament\y|\ydecreto[- ]ley|\yreal decreto\y|^ley \d|^decreto \d+/\d{4}|\yplan basico autonomico|\ydirectrices de ordenacion del territorio'),
    (3, 'patrimonio', '\yenajenacion|\ysubasta|\yventa de (la |las |los |el )?(parcela|solar|finca|inmueble|vivienda|local|suelo|bien)|\yconcesion (administrativa|demanial|de uso|del uso|para (el|la) (uso|explotacion|ocupacion))|\yuso privativo|\yquiosco|\ykiosco|\yarrendamiento (de|del) (una|un|la|el|las|los)? ?(vivienda|local|finca|parcela|nave|inmueble|solar|terreno|bien)|\ycesion (gratuita )?(de uso )?(de|del) (la |el |una |un )?(parcela|solar|terreno|inmueble|edificio|local|finca|bien)|\ypermuta|\ydesafectacion|\ymutacion demanial|\yinventario (municipal )?de bienes|\ypatrimonio municipal del suelo|\yvia(s)? pecuaria|\ydominio publico|\yrecuperacion de oficio|\ymonte(s)? (publico|vecinal|de utilidad publica)|\yderecho de superficie|\yexpropiacion forzosa|\yjustiprecio|\yocupacion temporal'),
    (4, 'obra', '\ylicitacion|\yadjudicacion (del contrato )?de (las |la )?obra|\ycontrato (de|del) obra|\y(proyecto|obras?) (basico y )?de ejecucion|\yobras? de (reparacion|mejora|renovacion|pavimentacion|asfaltado|acondicionamiento|rehabilitacion|construccion|ampliacion|reforma|adecuacion|sustitucion|instalacion|conservacion|mantenimiento|demolicion|cubierta)|\yasfaltad|\ypavimentacion|\yreasfaltado|\yacerado|\yalumbrado( publico)?|\yabastecimiento|\ysaneamiento|\yalcantarillado|\ycolector|\ytuberia|\ydeposito de agua|\yedar\y|\ydepuradora|\yestacion depuradora|\ybombeo|\y(construccion|obras?|proyecto|ampliacion|reforma|mejora|rehabilitacion|cubierta|cubricion|adecuacion|licitacion)\y.{0,40}\y(pabellon|piscina|polideportivo|campo de futbol|pista)|\ynuevo (pabellon|polideportivo)|\yarea de autocaravanas|\yurbanizacion (de|del) (la |el )?(calle|vial|avenida|plaza|camino|paseo|acceso|travesia)|\yc\.? ?p\.? ?[a-z]{1,3}-?\d|\ycarril bici|\y(obra|proyecto|construccion|mejora|ensanche|acondicionamiento|reparacion|rehabilitacion|variante|desdoblamiento|licitacion)s?\y.{0,40}\y(de la |del |de un |de una |de )?(carretera|travesia|glorieta|rotonda|puente|pasarela)|\yl?licencia(s)? (de|municipal de) obra|\yl?licencia urbanistica|\yreurbanizacion (de|del) (la |el )?(calle|vial|avenida|plaza|camino|paseo|acceso|travesia)|\ydeclaracion responsable (de|para) obra|\yprimera ocupacion|\ycedula de habitabilidad|\ycertificado (de eficiencia )?energetico|\yorden de ejecucion|\yruina|\ydemolicion|\yelectrificacion')) AS a(orden, tipo, patron)
  WHERE p ~ a.patron ORDER BY a.orden LIMIT 1;
$f$;
REVOKE ALL ON FUNCTION homes.radar_tipo_ajeno(text) FROM PUBLIC, anon, authenticated;

-- Devuelve {tipo, motivo}; tipo NULL = dudoso (lo decide el LLM en local).
CREATE OR REPLACE FUNCTION homes.radar_tipo_de(
  p_fuente text, p_clase text, p_categoria text, p_instrumento text, p_titulo text, p_objeto text, p_es_urbanismo boolean)
RETURNS text[]
LANGUAGE plpgsql IMMUTABLE PARALLEL SAFE
SET search_path = homes, pg_catalog
AS $f$
DECLARE
  tit text := homes.radar_tipo_norm(p_titulo);
  obj text := left(homes.radar_tipo_norm(p_objeto), 600);
  urb text;
  aj text[];
  t text;
BEGIN
  IF p_fuente = 'licencia' THEN RETURN ARRAY['obra', 'fuente:licencia']; END IF;
  urb := substring(tit FROM '(\yplan(es)? (general|parcial|especial|de ordenacion|de sectorizacion|director|de reforma interior|de mejora urbana)|\yp\.? ?g\.? ?o\.? ?u\.?\y|\ypgom\y|\yp\.? ?e\.? ?r\.? ?i\.?\y|\ypepri\y|\ynormas subsidiarias|\ynormas urbanisticas|\ynnss\y|\ymodificacion puntual|\ymodificacion (no )?(sustancial|estructural|pormenorizada)|\ymp\.? ?\d|\ympgm\y|\ypgm\y|\ypla (general|parcial|especial|de millora)|\yppu\y|\ypmu\y|\yestudio(s)? de detalle|\ye\.? ?d\.? ?\d|\yreparcel|\ycompensacion|\yuso excepcional|\ysuelo rustico|\ysuelo no urbanizable|\yproyecto de actuacion|\yautorizacion excepcional|\yactuacion(es)? (especificas )?de interes publico|\yuso provisional|\yequidistribucion|\ynormalizacion de fincas|\yunidad(es)? de (actuacion|ejecucion)|\yu\.? ?[ae]\.? ?-? ?\d|\yue[ .-]?\d|\yactuacion (aislada|integrada)|\ypai\y|\yprograma de actuacion|\yagrupacion de interes urbanistico|\yjunta de compensacion|\yproyecto(s)? de urbanizacion|\y(obras de )?urbanizacion (del|de la|de los) (sector|unidad|plan|ambito|poligono|ue|ua|area)|\ysector(es)? (de suelo )?(urbanizable|urbano|\d|[a-z]{1,4}[- ]?\d)|\ysuelo urbanizable|\yreclasificacion|\yrecalificacion|\yconvenio urbanistico|\ycatalogo (de|del) (bienes|patrimonio|edificios|proteccion|elementos)|\yordenanza.{0,60}(licencias? (urbanistica|de obra|de ocupacion|de primera)|edificacion|urbanizacion|construccion)|\yordenanza(s)? (municipal(es)? )?(de (la )?edificacion|urbanistic|de urbanizacion|de construccion|reguladora de (la )?(edificacion|urbanizacion|construccion)|de (usos|titulos habilitantes|intervencion urbanistica))|\yalineacion(es)?|\yrasante|\yordenacion (pormenorizada|detallada|estructural|urbanistica|volumetrica)|\yarea de (planeamiento|reparto|rehabilitacion|regeneracion)|\yarru?\y|\yape\.?\s?\d|\yapr\.?\s?\d|\yapi\.?\s?\d|\yapd\y|\yplan de (vivienda|accion territorial|ordenacion del territorio|ordenacion municipal)|\ytexto refundido|\yavance (del|de) (plan|planeamiento)|\yplaneamiento|\yplanejament|\yurbanistic|\yurbanisti|\yvivienda(s)? (protegida|de proteccion)|\yreserva de suelo|\ypgo\y|\yp\.g\.o\.|\yreforma interior|\yplano(s)? (n\.? ?\d+ )?(de |d.)?(la )?(ordenacion|ordenacio|zonificacion|calificacion|clasificacion|usos del suelo|gestion)|\yplanol|\yplanimetria|\yplan (insular|territorial|director|de informacion del territorio)|\yparcelacion|\yparcel.lacio|\ysegregacion|\yagregacion de (parcelas|fincas)|\yestudio(s)? de implantacion|\yinterpretacion (n|del|de la|num)|\yintegracion paisajistica|\yambiental (y territorial )?estrategic|\yed (per|de|para|del|en)\y|^pe\y|\ysaur?\y|\ysuz\y|\yuzp?\y|\ysub\y|\ysunc?\y|\yp[oeru]\.\d\d\.\d{3}|\yficha(s)? de (zona|ambito|ordenacion)|\yzonificacion|\yedificabilidad|\yaprovechamiento urbanistico|\yaa[ .-]?\d)');
  aj := homes.radar_tipo_ajeno(tit);
  IF aj IS NOT NULL AND urb IS NULL THEN RETURN ARRAY[aj[1], 'titulo:' || aj[2]]; END IF;
  IF urb IS NOT NULL AND tit ~ '^(\d+[.)-]? )?(aprobacion (inicial|provisional|definitiva) (de la |del |de )?)?(plan (general|parcial|especial|de reforma interior)|pla (general|parcial|especial|de millora)|proyecto de urbanizacion|projecte d.urbanitzacio|estudio de detalle|modificacion (puntual|menor|n)|modificacio puntual|normas (subsidiarias|urbanisticas)|programa de actuacion integrada|reparcelacion|proyecto de reparcelacion)' THEN RETURN ARRAY['urbanistica', 'titulo:' || urb]; END IF;
  IF urb IS NOT NULL THEN
    t := substring(tit FROM '(\ycalificacion ambiental|\yl?licencia (municipal )?de (actividad|apertura)|\yestablecimiento de hosteleria|\yfotovoltaic|\yeolic|\yaerogenerador|\ytermosolar|\yhidrogeno|\ybiogas|\ybiometano|\ylinea(s)? (electrica|aerea|subterranea|de (alta|media) tension|de evacuacion)|\ysubestacion|\yfibra optica|\yantena|\ytelefonia)'); IF t IS NOT NULL THEN RETURN ARRAY['actividad', 'titulo:' || t]; END IF;
    t := substring(tit FROM '(\ylicitacion|\yadjudicacion|\ycontrato de obra)'); IF t IS NOT NULL THEN RETURN ARRAY['obra', 'titulo:' || t]; END IF;
    t := substring(tit FROM '(\ypresupuest|\ycredito|\ytasa|\ytaxa\y|\yimpuesto|\yordenanza fiscal|\yordenanca fiscal|\yproceso selectivo|\ybases (de|para) (la )?convocatoria|\yconvocatoria (de|para) (una|un|dos|tres|\d)|\yplaza(s)? de (tecnic|auxiliar|administrativ|agente|policia|operari|arquitect|ingenier|letrad|conserje|peon|oficial|monitor)|\yjunta de gobierno)'); IF t IS NOT NULL THEN RETURN ARRAY['otro', 'titulo:' || t]; END IF;
    t := substring(tit FROM '(\yquiosco|\ykiosco|\yconcesion (administrativa|demanial|de uso)|\yuso privativo|\yenajenacion|\ysubasta|\yarrendamiento|\ypermuta)'); IF t IS NOT NULL THEN RETURN ARRAY['patrimonio', 'titulo:' || t]; END IF;
    RETURN ARRAY['urbanistica', 'titulo:' || urb];
  END IF;
  IF p_fuente = 'anuncio' THEN
    t := CASE p_clase WHEN 'planeamiento' THEN 'urbanistica' WHEN 'urbanismo_otro' THEN 'urbanistica' WHEN 'convenio' THEN 'urbanistica' WHEN 'vivienda_protegida' THEN 'urbanistica' WHEN 'licencia_obra' THEN 'obra' WHEN 'contratacion_licitacion' THEN 'obra' WHEN 'contratacion_adjudicacion' THEN 'obra' WHEN 'ambiental' THEN 'actividad' WHEN 'energia' THEN 'actividad' WHEN 'licencia_actividad' THEN 'actividad' WHEN 'enajenacion_patrimonio' THEN 'patrimonio' WHEN 'expropiacion' THEN 'patrimonio' WHEN 'normativa' THEN 'normativa' WHEN 'bando_aviso' THEN 'otro' END;
    IF t IS NOT NULL THEN RETURN ARRAY[t, 'clase:' || p_clase]; END IF;
  END IF;
  t := CASE p_instrumento WHEN 'Plan general' THEN 'urbanistica' WHEN 'Plan especial' THEN 'urbanistica' WHEN 'Plan parcial' THEN 'urbanistica' WHEN 'Estudio de detalle' THEN 'urbanistica' WHEN 'Gestión urbanística' THEN 'urbanistica' WHEN 'Convenio' THEN 'urbanistica' WHEN 'Proyecto de urbanización' THEN 'urbanistica' WHEN 'Catálogo y protección' THEN 'urbanistica' WHEN 'Vivienda protegida' THEN 'urbanistica' WHEN 'Evaluación ambiental' THEN 'urbanistica' WHEN 'Licencia' THEN 'obra' WHEN 'Certificado energético' THEN 'obra' WHEN 'Cédula de habitabilidad' THEN 'obra' WHEN 'Licitación de obra' THEN 'obra' WHEN 'Adjudicación de obra' THEN 'obra' WHEN 'Licencia de actividad' THEN 'actividad' WHEN 'Venta de suelo y patrimonio' THEN 'patrimonio' WHEN 'Expropiación' THEN 'patrimonio' WHEN 'Ordenanza' THEN 'normativa' END;
  IF t IS NOT NULL THEN RETURN ARRAY[t, 'instrumento:' || p_instrumento]; END IF;
  IF obj <> '' THEN
    urb := substring(obj FROM '(\yplan(es)? (general|parcial|especial|de ordenacion|de sectorizacion|director|de reforma interior|de mejora urbana)|\yp\.? ?g\.? ?o\.? ?u\.?\y|\ypgom\y|\yp\.? ?e\.? ?r\.? ?i\.?\y|\ypepri\y|\ynormas subsidiarias|\ynormas urbanisticas|\ynnss\y|\ymodificacion puntual|\ymodificacion (no )?(sustancial|estructural|pormenorizada)|\ymp\.? ?\d|\ympgm\y|\ypgm\y|\ypla (general|parcial|especial|de millora)|\yppu\y|\ypmu\y|\yestudio(s)? de detalle|\ye\.? ?d\.? ?\d|\yreparcel|\ycompensacion|\yuso excepcional|\ysuelo rustico|\ysuelo no urbanizable|\yproyecto de actuacion|\yautorizacion excepcional|\yactuacion(es)? (especificas )?de interes publico|\yuso provisional|\yequidistribucion|\ynormalizacion de fincas|\yunidad(es)? de (actuacion|ejecucion)|\yu\.? ?[ae]\.? ?-? ?\d|\yue[ .-]?\d|\yactuacion (aislada|integrada)|\ypai\y|\yprograma de actuacion|\yagrupacion de interes urbanistico|\yjunta de compensacion|\yproyecto(s)? de urbanizacion|\y(obras de )?urbanizacion (del|de la|de los) (sector|unidad|plan|ambito|poligono|ue|ua|area)|\ysector(es)? (de suelo )?(urbanizable|urbano|\d|[a-z]{1,4}[- ]?\d)|\ysuelo urbanizable|\yreclasificacion|\yrecalificacion|\yconvenio urbanistico|\ycatalogo (de|del) (bienes|patrimonio|edificios|proteccion|elementos)|\yordenanza.{0,60}(licencias? (urbanistica|de obra|de ocupacion|de primera)|edificacion|urbanizacion|construccion)|\yordenanza(s)? (municipal(es)? )?(de (la )?edificacion|urbanistic|de urbanizacion|de construccion|reguladora de (la )?(edificacion|urbanizacion|construccion)|de (usos|titulos habilitantes|intervencion urbanistica))|\yalineacion(es)?|\yrasante|\yordenacion (pormenorizada|detallada|estructural|urbanistica|volumetrica)|\yarea de (planeamiento|reparto|rehabilitacion|regeneracion)|\yarru?\y|\yape\.?\s?\d|\yapr\.?\s?\d|\yapi\.?\s?\d|\yapd\y|\yplan de (vivienda|accion territorial|ordenacion del territorio|ordenacion municipal)|\ytexto refundido|\yavance (del|de) (plan|planeamiento)|\yplaneamiento|\yplanejament|\yurbanistic|\yurbanisti|\yvivienda(s)? (protegida|de proteccion)|\yreserva de suelo|\ypgo\y|\yp\.g\.o\.|\yreforma interior|\yplano(s)? (n\.? ?\d+ )?(de |d.)?(la )?(ordenacion|ordenacio|zonificacion|calificacion|clasificacion|usos del suelo|gestion)|\yplanol|\yplanimetria|\yplan (insular|territorial|director|de informacion del territorio)|\yparcelacion|\yparcel.lacio|\ysegregacion|\yagregacion de (parcelas|fincas)|\yestudio(s)? de implantacion|\yinterpretacion (n|del|de la|num)|\yintegracion paisajistica|\yambiental (y territorial )?estrategic|\yed (per|de|para|del|en)\y|^pe\y|\ysaur?\y|\ysuz\y|\yuzp?\y|\ysub\y|\ysunc?\y|\yp[oeru]\.\d\d\.\d{3}|\yficha(s)? de (zona|ambito|ordenacion)|\yzonificacion|\yedificabilidad|\yaprovechamiento urbanistico|\yaa[ .-]?\d)');
    aj := homes.radar_tipo_ajeno(obj);
    IF urb IS NOT NULL AND aj IS NULL THEN RETURN ARRAY['urbanistica', 'objeto:' || urb]; END IF;
    IF aj IS NOT NULL AND urb IS NULL THEN RETURN ARRAY[aj[1], 'objeto:' || aj[2]]; END IF;
  END IF;
  IF tit ~ '^[\w .,_()-]{0,60}\.(pdf|docx?|zip|dwg|jpe?g|kmz)\y|^\d[\d-]{8,}|\yes (un|el nombre de un|la denominacion|el documento|un archivo|un documento)\y|^(transparencia|urbanismo|ordenanzas|instrumentos de planeamiento|expedientes urbanisticos|anuncios|edictos|tablon)\y.{0,40}$' THEN
    IF p_fuente = 'planeamiento' AND p_clase IN ('documento', 'registro') THEN RETURN ARRAY['urbanistica', 'titulo:documento']; END IF;
    RETURN ARRAY[NULL, 'titulo:vacio'];
  END IF;
  IF p_fuente = 'planeamiento' AND p_clase = 'registro' THEN
    urb := CASE WHEN tit !~ '^[0-9a-f]{8}-[0-9a-f]{4}-' THEN substring(tit FROM '(urbaniz|urbanis|zonificaci|estudis? de detall|memoria (ambiental|justificativa)|\ymem just|\y(pri|pu|pemu|pmu|eae|residencial|densidad|macrosector|subsector|poum|pxom|pxou|dsu|expropiacion|avance|avanc|mpg|calificacion|qualificacio|pp|ppi|sur|sup|su|sau|ua|ue|ur|pau|pe|ped|peri|rp|sg|nucleo|plano|planos|solares|sector|sectores|sectors|dotacional|suelo|ambito|ambit|zona|poligono|poligon|area|unidad|manzana|parcela|plan|pla|estudio|tomo|ordenacion|ordenacio|normas|modificacion|modificacio|catalogo|equipamiento|sistema general|sg[a-z]*)\y|(^|[^a-z0-9])[a-z]{1,6} ?[./-]? ?\d|^(?!(anti|auto|semi|post|pre|pro|ex|co|bio|eco|micro|super|inter|tele|multi|mini|socio)-)[a-z]{2,4}-[a-z]{3,}|\([a-z]{1,5}[- .]?([a-z]{1,5}[- .]?)?\d)') END;
    IF urb IS NOT NULL THEN RETURN ARRAY['urbanistica', 'registro:' || urb]; END IF;
    urb := substring(tit FROM '(\y(obras?|obres|proyectos?|projectes?|condicionament|acondicionamiento|reforma|rehabilitacio|construccion|construccio|ampliacion|ampliacio)\y)');
    IF urb IS NOT NULL THEN RETURN ARRAY['obra', 'registro:' || urb]; END IF;
    RETURN ARRAY['otro', 'registro:sin_senal'];
  END IF;
  RETURN ARRAY[NULL, 'sin_senal'];
END;
$f$;
REVOKE ALL ON FUNCTION homes.radar_tipo_de(text, text, text, text, text, text, boolean) FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION homes.radar_tipo_provisional(p_fuente text, p_es_urbanismo boolean, p_etiquetas text[])
RETURNS text LANGUAGE sql IMMUTABLE PARALLEL SAFE
AS $f$
  SELECT CASE WHEN p_fuente = 'licencia' THEN 'obra'
    WHEN p_es_urbanismo IS FALSE OR 'hace:no_urbanistico' = ANY (COALESCE(p_etiquetas, '{}')) THEN 'otro'
    ELSE 'urbanistica' END;
$f$;
REVOKE ALL ON FUNCTION homes.radar_tipo_provisional(text, boolean, text[]) FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION homes.radar_tipo_version() RETURNS text LANGUAGE sql IMMUTABLE AS $f$ SELECT 'tipo-2026-12-05.3'::text $f$;
-- Tipos válidos: 'urbanistica', 'obra', 'actividad', 'patrimonio', 'normativa', 'otro'


-- Tipo de unas fichas leyendo solo sus filas (por clave primaria / índice), como radar_etiquetar.
CREATE OR REPLACE FUNCTION homes.radar_tipificar(p_ids text[])
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_n integer;
BEGIN
  IF COALESCE(cardinality(p_ids), 0) = 0 THEN RETURN 0; END IF;
  WITH calc AS (
    SELECT p.id, 'planeamiento'::text AS fuente, p.titulo, p.es_urbanismo,
      homes.radar_tipo_de('planeamiento', p.clase, NULL, p.instrumento, p.titulo, d.objeto, p.es_urbanismo) AS r
    FROM homes.radar_ficha_plan p
    LEFT JOIN LATERAL (
      SELECT string_agg(x.valor, ' ' ORDER BY x.id) AS objeto
      FROM homes.proyecto_dato_extra x
      WHERE x.investigacion_id = p.inv_id AND x.publicable
        AND (x.bloque = 'programa' OR homes.radar_norm(x.etiqueta) ~ '^(objeto|actividad|contenido)')
    ) d ON true
    WHERE p.id = ANY (p_ids)
    UNION ALL
    SELECT a.id, 'anuncio', a.titulo, NULL,
      homes.radar_tipo_de('anuncio', a.clase, a.categoria, a.instrumento, a.titulo, NULL, NULL)
    FROM homes.radar_anuncio a WHERE a.id = ANY (p_ids)
    UNION ALL
    SELECT l.id, 'licencia', l.titulo, NULL, ARRAY['obra', 'fuente:licencia']
    FROM homes.radar_licencia l WHERE l.id = ANY (p_ids)
  ), w AS (
    INSERT INTO homes.radar_tipo AS t (id, tipo, origen, motivo, version, huella, actualizado_at)
    SELECT c.id, COALESCE(c.r[1], homes.radar_tipo_provisional(c.fuente, c.es_urbanismo, e.etiquetas)),
      CASE WHEN c.r[1] IS NULL THEN 'provisional' ELSE 'regla' END, c.r[2], homes.radar_tipo_version(),
      md5(COALESCE(c.titulo, '')), now()
    FROM calc c LEFT JOIN homes.radar_etiqueta e ON e.id = c.id
    ON CONFLICT (id) DO UPDATE SET tipo = EXCLUDED.tipo, origen = EXCLUDED.origen, motivo = EXCLUDED.motivo,
      version = EXCLUDED.version, huella = EXCLUDED.huella, actualizado_at = now()
    -- Lo decidido por el LLM o a mano se respeta mientras no cambie el título.
    WHERE (t.origen NOT IN ('llm', 'manual') OR t.huella IS DISTINCT FROM EXCLUDED.huella)
      AND (t.tipo, t.origen, t.motivo, t.version, t.huella) IS DISTINCT FROM
          (EXCLUDED.tipo, EXCLUDED.origen, EXCLUDED.motivo, EXCLUDED.version, EXCLUDED.huella)
    RETURNING 1
  )
  SELECT count(*) INTO v_n FROM w;
  RETURN v_n;
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_tipificar(text[]) FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION homes.radar_etiquetar(p_ids text[])
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_n integer;
BEGIN
  IF COALESCE(cardinality(p_ids), 0) = 0 THEN RETURN 0; END IF;
  WITH calc AS (
    SELECT p.id, homes.radar_etiquetas_de('planeamiento', p.titulo, p.instrumento, p.usos, p.viviendas, p.es_urbanismo,
      i.resumen, d.objeto, d.cifras, d.promotores) AS etiquetas
    FROM homes.radar_ficha_plan p
    LEFT JOIN homes.proyecto_investigacion i ON i.id = p.inv_id
    LEFT JOIN LATERAL (
      SELECT string_agg(x.valor, ' ' ORDER BY x.id) FILTER (WHERE x.bloque = 'programa' OR homes.radar_norm(x.etiqueta) ~ '^(objeto|actividad|contenido)') AS objeto,
             string_agg(x.etiqueta || ' ' || x.valor, ' ' ORDER BY x.id) FILTER (WHERE x.bloque IN ('cifras', 'programa')) AS cifras,
             array_agg(x.valor ORDER BY x.id) FILTER (WHERE x.bloque = 'actores' AND x.clave = 'promotor') AS promotores
      FROM homes.proyecto_dato_extra x
      WHERE x.investigacion_id = p.inv_id AND x.bloque IN ('programa', 'cifras', 'actores') AND x.publicable
    ) d ON true
    WHERE p.id = ANY (p_ids)
    UNION ALL
    SELECT a.id, homes.radar_etiquetas_de('anuncio', a.titulo, a.instrumento, a.usos, a.viviendas, NULL, a.buscar, NULL, NULL, NULL)
    FROM homes.radar_anuncio a WHERE a.id = ANY (p_ids)
    UNION ALL
    SELECT l.id, homes.radar_etiquetas_de('licencia', l.titulo, NULL, l.usos, l.viviendas, NULL, NULL, NULL, NULL, NULL)
    FROM homes.radar_licencia l WHERE l.id = ANY (p_ids)
  ), w AS (
    INSERT INTO homes.radar_etiqueta AS e (id, etiquetas, actualizado_at)
    SELECT id, etiquetas, now() FROM calc
    ON CONFLICT (id) DO UPDATE SET etiquetas = EXCLUDED.etiquetas, actualizado_at = now()
    WHERE e.etiquetas IS DISTINCT FROM EXCLUDED.etiquetas
    RETURNING 1
  )
  SELECT count(*) INTO v_n FROM w;
  -- Los anuncios marcan que se han revisado aunque no cambien sus etiquetas.
  UPDATE homes.radar_etiqueta e SET actualizado_at = now()
  FROM homes.radar_anuncio a WHERE a.id = e.id AND e.id = ANY (p_ids) AND e.actualizado_at < a.generado_at;
  -- Tipo de registro de las mismas fichas (homes.radar_tipo).
  PERFORM homes.radar_tipificar(p_ids);
  RETURN v_n;
END;
$$;

CREATE OR REPLACE FUNCTION homes.radar_indice_sincronizar(p_plan_ids text[], p_fuentes text[] DEFAULT ARRAY['licencia'::text, 'anuncio'::text])
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'homes', 'pg_catalog'
AS $f$
DECLARE
  v_ids text[] := COALESCE(p_plan_ids, '{}');
  v_cambiadas text[];
  v_borradas text[];
  v_eventos integer;
BEGIN
  DROP TABLE IF EXISTS radar_indice_nuevo;
  CREATE TEMP TABLE radar_indice_nuevo ON COMMIT DROP AS
  SELECT f.id, f.fuente,
    -- «Operación»: expediente vivo y principal cuyo tipo es urbanístico o licencia/obra (antes: es_urbanismo
    -- y sin la etiqueta hace:no_urbanistico). El resto de tipos se ve filtrando por tipo.
    (f.clase = 'operacion' AND f.principal AND tp.tipo IN ('urbanistica', 'obra')) IS TRUE AS operacion,
    f.titulo, f.municipio, f.municipio_slug, f.provincia, f.lat, f.lng, COALESCE(f.ubicacion_exacta, false) AS ubicacion_exacta,
    -- Lo que no es operación urbanística ni licencia u obra no lleva etapa, ni un instrumento de otro tipo.
    CASE WHEN tp.tipo IN ('urbanistica', 'obra') THEN f.etapa END AS etapa,
    CASE WHEN homes.radar_tipo_instrumento(f.instrumento) IS NULL OR homes.radar_tipo_instrumento(f.instrumento) = tp.tipo THEN f.instrumento END AS instrumento,
    COALESCE(f.usos, '{}') AS usos, f.viviendas,
    GREATEST(f.superficie_m2, f.edificabilidad_m2) AS sup_max, COALESCE(f.tiene_promotor, false) AS tiene_promotor,
    f.hito_fecha, COALESCE(f.completitud, 0) AS completitud, left(COALESCE(f.buscar, ''), 600) AS buscar,
    COALESCE(e.etiquetas, '{}') AS etiquetas,
    homes.radar_distrito_de(f.municipio_slug, l.distrito, f.lat, f.lng, COALESCE(f.ubicacion_exacta, false)) AS distrito,
    tp.tipo,
    (f.clase = 'operacion' AND f.principal) IS TRUE AS expediente
  FROM homes.radar_ficha f
  LEFT JOIN homes.radar_etiqueta e ON e.id = f.id
  LEFT JOIN homes.radar_licencia l ON f.fuente = 'licencia' AND l.id = f.id
  CROSS JOIN LATERAL (SELECT COALESCE((SELECT t.tipo FROM homes.radar_tipo t WHERE t.id = f.id),
    homes.radar_tipo_provisional(f.fuente, f.es_urbanismo, e.etiquetas)) AS tipo) tp
  WHERE f.fuente = ANY (p_fuentes) OR (f.fuente = 'planeamiento' AND f.id = ANY (v_ids));
  ALTER TABLE radar_indice_nuevo ADD PRIMARY KEY (id);

  WITH b AS (
    DELETE FROM homes.radar_indice i
    WHERE (i.fuente = ANY (p_fuentes) OR (i.fuente = 'planeamiento' AND i.id = ANY (v_ids)))
      AND NOT EXISTS (SELECT 1 FROM radar_indice_nuevo n WHERE n.id = i.id)
    RETURNING i.id)
  SELECT array_agg(id) INTO v_borradas FROM b;

  WITH w AS (
    INSERT INTO homes.radar_indice AS i
    SELECT * FROM radar_indice_nuevo
    ON CONFLICT (id) DO UPDATE SET
      fuente = EXCLUDED.fuente,
    operacion = EXCLUDED.operacion,
    titulo = EXCLUDED.titulo,
    municipio = EXCLUDED.municipio,
    municipio_slug = EXCLUDED.municipio_slug,
    provincia = EXCLUDED.provincia,
    lat = EXCLUDED.lat,
    lng = EXCLUDED.lng,
    ubicacion_exacta = EXCLUDED.ubicacion_exacta,
    etapa = EXCLUDED.etapa,
    instrumento = EXCLUDED.instrumento,
    usos = EXCLUDED.usos,
    viviendas = EXCLUDED.viviendas,
    sup_max = EXCLUDED.sup_max,
    tiene_promotor = EXCLUDED.tiene_promotor,
    hito_fecha = EXCLUDED.hito_fecha,
    completitud = EXCLUDED.completitud,
    buscar = EXCLUDED.buscar,
    etiquetas = EXCLUDED.etiquetas,
    distrito = EXCLUDED.distrito,
    tipo = EXCLUDED.tipo,
    expediente = EXCLUDED.expediente
    WHERE (i.fuente, i.operacion, i.titulo, i.municipio, i.municipio_slug, i.provincia, i.lat, i.lng, i.ubicacion_exacta, i.etapa, i.instrumento, i.usos, i.viviendas, i.sup_max, i.tiene_promotor, i.hito_fecha, i.completitud, i.buscar, i.etiquetas, i.distrito, i.tipo, i.expediente) IS DISTINCT FROM (EXCLUDED.fuente, EXCLUDED.operacion, EXCLUDED.titulo, EXCLUDED.municipio, EXCLUDED.municipio_slug, EXCLUDED.provincia, EXCLUDED.lat, EXCLUDED.lng, EXCLUDED.ubicacion_exacta, EXCLUDED.etapa, EXCLUDED.instrumento, EXCLUDED.usos, EXCLUDED.viviendas, EXCLUDED.sup_max, EXCLUDED.tiene_promotor, EXCLUDED.hito_fecha, EXCLUDED.completitud, EXCLUDED.buscar, EXCLUDED.etiquetas, EXCLUDED.distrito, EXCLUDED.tipo, EXCLUDED.expediente)
    RETURNING i.id)
  SELECT array_agg(id) INTO v_cambiadas FROM w;

  v_eventos := homes.radar_eventos(v_cambiadas);

  IF v_cambiadas IS NOT NULL OR v_borradas IS NOT NULL OR NOT EXISTS (SELECT 1 FROM homes.radar_cache WHERE clave = 'opciones') THEN
    PERFORM homes.radar_cache_opciones();
  END IF;

  RETURN jsonb_build_object('recalculadas', cardinality(v_ids), 'cambiadas', COALESCE(cardinality(v_cambiadas), 0),
    'borradas', COALESCE(cardinality(v_borradas), 0), 'eventos', v_eventos);
END;
$f$
;

CREATE OR REPLACE FUNCTION homes.radar_buscar(p jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO 'homes', 'pg_catalog'
AS $function$
DECLARE
  v_alcance text := COALESCE(NULLIF(p->>'alcance', ''), 'novedades');
  v_ids text[] := CASE WHEN jsonb_typeof(p->'ids') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'ids')) END;
  v_zp text[] := CASE WHEN jsonb_typeof(p->'zonaProvincias') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'zonaProvincias')) END;
  v_zm text[] := CASE WHEN jsonb_typeof(p->'zonaMunicipios') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'zonaMunicipios')) END;
  v_zd text[] := CASE WHEN jsonb_typeof(p->'zonaDistritos') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'zonaDistritos')) END;
  v_etapa text := NULLIF(p->>'etapa', '');
  v_tipos text[] := CASE WHEN jsonb_typeof(p->'tipos') = 'array' THEN NULLIF(ARRAY(SELECT DISTINCT x FROM jsonb_array_elements_text(p->'tipos') x WHERE x IN ('urbanistica', 'obra', 'actividad', 'patrimonio', 'normativa', 'otro')), '{}') END;
  v_orden text := COALESCE(NULLIF(p->>'orden', ''), 'reciente');
  v_pagina integer := GREATEST(COALESCE(CASE WHEN p->>'pagina' ~ '^\d{1,6}$' THEN (p->>'pagina')::int END, 1), 1);
  v_por integer := LEAST(GREATEST(COALESCE(CASE WHEN p->>'porPagina' ~ '^\d{1,5}$' THEN (p->>'porPagina')::int END, 25), 1), 5000);
  v_mapa boolean := COALESCE((p->>'mapa')::boolean, false);
  v_desde date := homes.radar_fecha(p->>'desde');
  v_hasta date := homes.radar_fecha(p->>'hasta');
  v_w text[] := ARRAY['true'];
  v_order text;
  v_palabra text;
  v_out jsonb;
  v_lat double precision;
  v_lng double precision;
  v_radio double precision;
BEGIN
  IF v_ids IS NOT NULL THEN
    v_w := v_w || format('i.id = ANY (%L::text[])', v_ids);
  END IF;
  -- Qué tipos entran. Con ids (cartera, fichas sueltas) no se filtra, salvo en los avisos (soloIds):
  -- ahí los ids son las fichas con eventos y la búsqueda guardada decide los tipos.
  -- Sin «tipos»: como siempre (operaciones urbanísticas y licencias u obras; el archivo, todo).
  -- Con «tipos»: expedientes de esos tipos (en el archivo, también registros y documentos).
  IF v_ids IS NULL OR COALESCE((p->>'soloIds')::boolean, false) THEN
    IF v_tipos IS NULL THEN
      IF v_alcance <> 'archivo' THEN v_w := v_w || 'i.operacion'::text; END IF;
    ELSE
      IF v_alcance <> 'archivo' THEN v_w := v_w || 'i.expediente'::text; END IF;
      v_w := v_w || format('i.tipo = ANY (%L::text[])', v_tipos);
    END IF;
  END IF;
  IF v_ids IS NULL THEN
    IF v_alcance = 'novedades' THEN v_w := v_w || format('i.hito_fecha >= %L::date', current_date - 365); END IF;
  END IF;
  IF v_zp IS NOT NULL OR v_zm IS NOT NULL OR v_zd IS NOT NULL THEN
    v_w := v_w || format('(i.provincia = ANY (%L::text[]) OR i.municipio_slug = ANY (%L::text[]) OR i.distrito = ANY (%L::text[]))',
      COALESCE(v_zp, '{}'), COALESCE(v_zm, '{}'), COALESCE(v_zd, '{}'));
  END IF;
  IF NULLIF(p->>'provincia', '') IS NOT NULL THEN v_w := v_w || format('i.provincia = %L', p->>'provincia'); END IF;
  IF NULLIF(p->>'municipio', '') IS NOT NULL THEN v_w := v_w || format('i.municipio_slug = %L', p->>'municipio'); END IF;
  IF NULLIF(p->>'uso', '') IS NOT NULL THEN v_w := v_w || format('%L = ANY (i.usos)', p->>'uso'); END IF;
  IF NULLIF(p->>'instrumento', '') IS NOT NULL THEN v_w := v_w || format('i.instrumento = %L', p->>'instrumento'); END IF;
  IF v_desde IS NOT NULL THEN v_w := v_w || format('i.hito_fecha >= %L::date', v_desde); END IF;
  IF v_hasta IS NOT NULL THEN v_w := v_w || format('i.hito_fecha <= %L::date', v_hasta); END IF;
  IF p->>'minViviendas' ~ '^\d{1,9}$' THEN v_w := v_w || format('i.viviendas >= %s', (p->>'minViviendas')::bigint); END IF;
  IF p->>'minSuperficie' ~ '^\d{1,9}$' THEN v_w := v_w || format('i.sup_max >= %s', (p->>'minSuperficie')::bigint); END IF;
  IF NULLIF(p->>'hace', '') IS NOT NULL THEN v_w := v_w || format('i.etiquetas @> ARRAY[%L]', 'hace:' || (p->>'hace')); END IF;
  IF NULLIF(p->>'vivienda', '') IS NOT NULL THEN v_w := v_w || format('i.etiquetas @> ARRAY[%L]', 'viv:' || (p->>'vivienda')); END IF;
  IF NULLIF(p->>'quien', '') IS NOT NULL THEN v_w := v_w || format('i.etiquetas @> ARRAY[%L]', 'quien:' || (p->>'quien')); END IF;
  IF NULLIF(p->>'senal', '') IS NOT NULL THEN v_w := v_w || format('i.etiquetas @> ARRAY[%L]', 'senal:' || (p->>'senal')); END IF;
  IF COALESCE((p->>'conPromotor')::boolean, false) THEN v_w := v_w || 'i.tiene_promotor'::text; END IF;
  IF COALESCE((p->>'conUbicacion')::boolean, false) THEN v_w := v_w || 'i.ubicacion_exacta'::text; END IF;
  -- Cercanía a una dirección: solo lo que tiene ubicación exacta (bbox por índice + distancia real).
  IF jsonb_typeof(p->'cerca') = 'object' AND (p->'cerca'->>'lat') ~ '^-?\d+(\.\d+)?$' AND (p->'cerca'->>'lng') ~ '^-?\d+(\.\d+)?$' THEN
    v_lat := (p->'cerca'->>'lat')::double precision;
    v_lng := (p->'cerca'->>'lng')::double precision;
    v_radio := LEAST(GREATEST(COALESCE(CASE WHEN p->'cerca'->>'radio' ~ '^\d{1,5}$' THEN (p->'cerca'->>'radio')::double precision END, 500), 100), 3000);
    v_w := v_w || 'i.ubicacion_exacta'::text;
    v_w := v_w || format('i.lat BETWEEN %s AND %s AND i.lng BETWEEN %s AND %s',
      v_lat - v_radio / 111000.0, v_lat + v_radio / 111000.0,
      v_lng - v_radio / (111000.0 * cos(radians(v_lat))), v_lng + v_radio / (111000.0 * cos(radians(v_lat))));
    v_w := v_w || format('homes.haversine_m(%s, %s, i.lng, i.lat) <= %s', v_lng, v_lat, v_radio);
  END IF;
  FOR v_palabra IN
    SELECT w FROM regexp_split_to_table(homes.radar_plano(left(COALESCE(p->>'q', ''), 200)), '\s+') AS w WHERE length(w) > 0 LIMIT 8
  LOOP
    v_w := v_w || format('i.buscar LIKE %L', '%' || replace(replace(replace(v_palabra, '\', '\\'), '%', '\%'), '_', '\_') || '%');
  END LOOP;

  v_order := CASE v_orden
      WHEN 'viviendas' THEN 'i.viviendas DESC NULLS LAST, '
      WHEN 'superficie' THEN 'i.sup_max DESC NULLS LAST, '
      WHEN 'completitud' THEN 'i.completitud DESC, '
      WHEN 'nombre' THEN 'i.titulo ASC, '
      WHEN 'distancia' THEN CASE WHEN v_lat IS NOT NULL THEN format('homes.haversine_m(%s, %s, i.lng, i.lat), ', v_lng, v_lat) ELSE '' END
      ELSE '' END || 'i.hito_fecha DESC NULLS LAST, i.completitud DESC, i.id';

  -- Solo ids (avisos): sin tarjetas, recuentos ni mapa.
  IF COALESCE((p->>'soloIds')::boolean, false) THEN
    EXECUTE format('SELECT COALESCE(jsonb_agg(x.id), ''[]''::jsonb) FROM (SELECT i.id FROM homes.radar_indice i WHERE %s AND %s LIMIT 5000) x',
      array_to_string(v_w, ' AND '), CASE WHEN v_etapa IS NULL THEN 'true' ELSE format('i.etapa = %L', v_etapa) END) INTO v_out;
    RETURN jsonb_build_object('ids', v_out);
  END IF;

  EXECUTE format($q$
    WITH base AS MATERIALIZED (
      SELECT i.id, i.titulo, i.municipio, i.municipio_slug, i.lat, i.lng, i.ubicacion_exacta, i.etapa,
        i.viviendas, i.sup_max, i.completitud, i.tiene_promotor, i.hito_fecha, i.etiquetas, i.distrito, i.tipo, i.instrumento
      FROM homes.radar_indice i
      WHERE %1$s
    ),
    filtrado AS MATERIALIZED (
      SELECT * FROM base i WHERE %2$s
    ),
    pagina AS (
      SELECT i.id, i.etiquetas, i.distrito, i.tipo, i.etapa, i.instrumento, row_number() OVER (ORDER BY %3$s) AS ord
      FROM (SELECT * FROM filtrado i ORDER BY %3$s OFFSET %4$s LIMIT %5$s) i
    )
    SELECT jsonb_build_object(
      'total', (SELECT count(*) FROM filtrado),
      'pagina', %6$s,
      'porPagina', %5$s,
      'filas', COALESCE((SELECT jsonb_agg(homes.radar_tarjeta(rf) || jsonb_build_object('etiquetas', to_jsonb(pg.etiquetas), 'distrito', pg.distrito,
          'tipo', pg.tipo, 'etapa', pg.etapa, 'instrumento', pg.instrumento) ORDER BY pg.ord)
        FROM pagina pg JOIN homes.radar_ficha rf ON rf.id = pg.id), '[]'::jsonb),
      'etapas', COALESCE((SELECT jsonb_object_agg(etapa, n) FROM (SELECT etapa, count(*) n FROM base WHERE etapa IS NOT NULL GROUP BY etapa) e), '{}'::jsonb),
      'resumen', (SELECT jsonb_build_object(
        'municipios', count(DISTINCT municipio_slug),
        'conViviendas', count(*) FILTER (WHERE viviendas IS NOT NULL),
        'viviendas', COALESCE(sum(viviendas), 0),
        'conPromotor', count(*) FILTER (WHERE tiene_promotor),
        'ubicadas', count(*) FILTER (WHERE lat IS NOT NULL)
      ) FROM filtrado),
      'puntos', %7$s
    )$q$,
    array_to_string(v_w, ' AND '),
    CASE WHEN v_etapa IS NULL THEN 'true' ELSE format('i.etapa = %L', v_etapa) END,
    v_order,
    (v_pagina - 1) * v_por,
    v_por,
    v_pagina,
    CASE WHEN v_mapa THEN $m$COALESCE((
      SELECT jsonb_agg(jsonb_build_object('id', m.id, 'titulo', m.titulo, 'lat', m.lat, 'lng', m.lng,
        'etapa', m.etapa, 'tipo', m.tipo, 'exacta', m.ubicacion_exacta, 'municipio', m.municipio, 'viviendas', m.viviendas))
      FROM (SELECT * FROM filtrado WHERE lat IS NOT NULL ORDER BY ubicacion_exacta DESC, hito_fecha DESC NULLS LAST LIMIT 2500) m
    ), '[]'::jsonb)$m$ ELSE 'NULL::jsonb' END
  ) INTO v_out;
  RETURN v_out;
END;
$function$;

REVOKE ALL ON FUNCTION homes.radar_etiquetar(text[]) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION homes.radar_indice_sincronizar(text[], text[]) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION homes.radar_buscar(jsonb) FROM PUBLIC, anon, authenticated;

-- El índice de tipo se crea en la carga inicial (subir.py), por el pooler de sesión y CONCURRENTLY.

COMMIT;
